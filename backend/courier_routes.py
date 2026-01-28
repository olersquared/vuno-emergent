"""Courier-specific routes"""
from fastapi import APIRouter, HTTPException, Depends
from motor.motor_asyncio import AsyncIOMotorDatabase
from typing import Optional, Dict
from datetime import datetime

from models import UserRole, OrderStatus, CourierStatus
from auth import require_role
from services import calculate_courier_earnings

router = APIRouter(prefix="/courier", tags=["courier"])

db: Optional[AsyncIOMotorDatabase] = None

def set_db(database: AsyncIOMotorDatabase):
    global db
    db = database

@router.put("/status")
async def update_courier_status(
    status: CourierStatus,
    location: Optional[Dict[str, float]] = None,
    current_user: dict = Depends(require_role([UserRole.COURIER]))
):
    """Update courier online/offline status and location"""
    update_data = {"status": status}
    
    if location:
        update_data["current_location"] = location
        update_data["last_location_update"] = datetime.utcnow()
    
    result = await db.courier_profiles.update_one(
        {"user_id": current_user["sub"]},
        {"$set": update_data}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Courier profile not found")
    
    return {"message": "Status updated", "status": status}

@router.get("/available-orders")
async def get_available_orders(
    limit: int = 20,
    current_user: dict = Depends(require_role([UserRole.COURIER]))
):
    """Get available orders for courier to accept"""
    # Get courier profile to check availability zones
    courier_profile = await db.courier_profiles.find_one(
        {"user_id": current_user["sub"]},
        {"_id": 0}
    )
    
    if not courier_profile:
        raise HTTPException(status_code=404, detail="Courier profile not found")
    
    # Find unassigned orders
    orders = await db.orders.find(
        {
            "status": OrderStatus.PENDING,
            "courier_id": None
        },
        {"_id": 0}
    ).sort("created_at", -1).limit(limit).to_list(limit)
    
    return orders

@router.post("/orders/{order_id}/accept")
async def accept_order(
    order_id: str,
    current_user: dict = Depends(require_role([UserRole.COURIER]))
):
    """Accept an available order"""
    # Check courier is available
    courier_profile = await db.courier_profiles.find_one({"user_id": current_user["sub"]})
    
    if not courier_profile:
        raise HTTPException(status_code=404, detail="Courier profile not found")
    
    if courier_profile.get("status") != CourierStatus.AVAILABLE:
        raise HTTPException(status_code=400, detail="You must be available to accept orders")
    
    # Check order is still available
    order = await db.orders.find_one({"id": order_id})
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if order["status"] != OrderStatus.PENDING or order.get("courier_id"):
        raise HTTPException(status_code=400, detail="Order no longer available")
    
    # Assign order to courier
    await db.orders.update_one(
        {"id": order_id},
        {"$set": {
            "courier_id": current_user["sub"],
            "status": OrderStatus.ASSIGNED,
            "accepted_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }}
    )
    
    # Update courier status
    await db.courier_profiles.update_one(
        {"user_id": current_user["sub"]},
        {"$set": {"status": CourierStatus.BUSY}}
    )
    
    return {"message": "Order accepted", "order_id": order_id}

@router.post("/orders/{order_id}/reject")
async def reject_order(
    order_id: str,
    reason: Optional[str] = None,
    current_user: dict = Depends(require_role([UserRole.COURIER]))
):
    """Reject an assigned order (before pickup)"""
    order = await db.orders.find_one({"id": order_id})
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if order.get("courier_id") != current_user["sub"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    if order["status"] not in [OrderStatus.ASSIGNED]:
        raise HTTPException(status_code=400, detail="Cannot reject order at this stage")
    
    # Reset order to pending
    await db.orders.update_one(
        {"id": order_id},
        {"$set": {
            "courier_id": None,
            "status": OrderStatus.PENDING,
            "rejection_reason": reason,
            "updated_at": datetime.utcnow()
        }}
    )
    
    # Update courier status back to available
    await db.courier_profiles.update_one(
        {"user_id": current_user["sub"]},
        {"$set": {"status": CourierStatus.AVAILABLE}}
    )
    
    return {"message": "Order rejected"}

@router.get("/earnings")
async def get_earnings(
    period: str = "today",  # today, week, month
    current_user: dict = Depends(require_role([UserRole.COURIER]))
):
    """Get courier earnings summary"""
    from datetime import timedelta
    
    # Calculate date range
    now = datetime.utcnow()
    if period == "today":
        start_date = datetime(now.year, now.month, now.day)
    elif period == "week":
        start_date = now - timedelta(days=7)
    elif period == "month":
        start_date = now - timedelta(days=30)
    else:
        start_date = datetime(now.year, now.month, now.day)
    
    # Get completed orders
    orders = await db.orders.find(
        {
            "courier_id": current_user["sub"],
            "status": OrderStatus.DELIVERED,
            "delivery_time": {"$gte": start_date}
        },
        {"_id": 0, "quote.total_price": 1}
    ).to_list(1000)
    
    # Calculate earnings (70% of order amount)
    total_earnings = sum(
        calculate_courier_earnings(order.get("quote", {}).get("total_price", 0))
        for order in orders
    )
    
    courier_profile = await db.courier_profiles.find_one(
        {"user_id": current_user["sub"]},
        {"_id": 0, "total_deliveries": 1, "rating": 1}
    )
    
    return {
        "period": period,
        "earnings": round(total_earnings, 2),
        "deliveries_count": len(orders),
        "total_deliveries": courier_profile.get("total_deliveries", 0) if courier_profile else 0,
        "rating": courier_profile.get("rating", 0) if courier_profile else 0
    }

@router.get("/stats")
async def get_courier_stats(
    current_user: dict = Depends(require_role([UserRole.COURIER]))
):
    """Get courier performance statistics"""
    courier_profile = await db.courier_profiles.find_one(
        {"user_id": current_user["sub"]},
        {"_id": 0}
    )
    
    if not courier_profile:
        raise HTTPException(status_code=404, detail="Courier profile not found")
    
    # Get active order
    active_order = await db.orders.find_one(
        {
            "courier_id": current_user["sub"],
            "status": {"$in": [OrderStatus.ASSIGNED, OrderStatus.PICKUP, OrderStatus.EN_ROUTE]}
        },
        {"_id": 0}
    )
    
    # Today's deliveries
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    today_deliveries = await db.orders.count_documents({
        "courier_id": current_user["sub"],
        "status": OrderStatus.DELIVERED,
        "delivery_time": {"$gte": today_start}
    })
    
    return {
        "profile": courier_profile,
        "active_order": active_order,
        "today_deliveries": today_deliveries
    }
