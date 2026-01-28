"""Admin management routes"""
from fastapi import APIRouter, HTTPException, Depends, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from typing import List, Optional, Dict
from datetime import datetime, timedelta
import uuid

from models import UserRole, KYCStatus, OrderStatus
from auth import require_role

router = APIRouter(prefix="/admin", tags=["admin"])

db: Optional[AsyncIOMotorDatabase] = None

def set_db(database: AsyncIOMotorDatabase):
    global db
    db = database

@router.get("/dashboard")
async def get_dashboard_stats(
    current_user: dict = Depends(require_role([UserRole.ADMIN]))
):
    """Get admin dashboard statistics"""
    # Get user counts
    total_users = await db.users.count_documents({})
    customers = await db.users.count_documents({"role": UserRole.CUSTOMER})
    couriers = await db.users.count_documents({"role": UserRole.COURIER})
    merchants = await db.users.count_documents({"role": UserRole.MERCHANT})
    
    # Get order stats
    total_orders = await db.orders.count_documents({})
    active_orders = await db.orders.count_documents({
        "status": {"$in": [OrderStatus.PENDING, OrderStatus.ASSIGNED, OrderStatus.PICKUP, OrderStatus.EN_ROUTE]}
    })
    completed_orders = await db.orders.count_documents({"status": OrderStatus.DELIVERED})
    
    # Get courier stats
    active_couriers = await db.courier_profiles.count_documents({"status": "available"})
    busy_couriers = await db.courier_profiles.count_documents({"status": "busy"})
    
    # Calculate revenue (mock - would come from payment records)
    orders_with_quotes = await db.orders.find(
        {"status": OrderStatus.DELIVERED},
        {"_id": 0, "quote.total_price": 1}
    ).to_list(1000)
    
    total_revenue = sum(order.get("quote", {}).get("total_price", 0) for order in orders_with_quotes)
    
    return {
        "users": {
            "total": total_users,
            "customers": customers,
            "couriers": couriers,
            "merchants": merchants
        },
        "orders": {
            "total": total_orders,
            "active": active_orders,
            "completed": completed_orders
        },
        "couriers_status": {
            "active": active_couriers,
            "busy": busy_couriers,
            "offline": couriers - active_couriers - busy_couriers
        },
        "revenue": {
            "total": round(total_revenue, 2),
            "platform_fee": round(total_revenue * 0.3, 2)
        }
    }

@router.get("/users")
async def get_users(
    role: Optional[str] = None,
    kyc_status: Optional[str] = None,
    limit: int = 50,
    current_user: dict = Depends(require_role([UserRole.ADMIN]))
):
    """Get all users with filters"""
    query = {}
    if role:
        query["role"] = role
    if kyc_status:
        query["kyc_status"] = kyc_status
    
    users = await db.users.find(query, {"_id": 0, "hashed_password": 0}).limit(limit).to_list(limit)
    return users

@router.put("/users/{user_id}/kyc")
async def update_kyc_status(
    user_id: str,
    new_status: KYCStatus,
    notes: Optional[str] = None,
    current_user: dict = Depends(require_role([UserRole.ADMIN]))
):
    """Update user KYC status"""
    result = await db.users.update_one(
        {"id": user_id},
        {"$set": {
            "kyc_status": new_status,
            "kyc_notes": notes,
            "kyc_updated_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {"message": "KYC status updated", "status": new_status}

@router.put("/users/{user_id}/activate")
async def toggle_user_activation(
    user_id: str,
    is_active: bool,
    current_user: dict = Depends(require_role([UserRole.ADMIN]))
):
    """Activate or deactivate user account"""
    result = await db.users.update_one(
        {"id": user_id},
        {"$set": {"is_active": is_active, "updated_at": datetime.utcnow()}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {"message": f"User {'activated' if is_active else 'deactivated'}"}

@router.get("/couriers")
async def get_couriers(
    status: Optional[str] = None,
    current_user: dict = Depends(require_role([UserRole.ADMIN]))
):
    """Get all couriers with their profiles"""
    query = {}
    if status:
        query["status"] = status
    
    couriers = await db.courier_profiles.find(query, {"_id": 0}).to_list(100)
    
    # Enrich with user data
    for courier in couriers:
        user = await db.users.find_one(
            {"id": courier["user_id"]},
            {"_id": 0, "full_name": 1, "email": 1, "phone": 1, "is_active": 1}
        )
        if user:
            courier["user"] = user
    
    return couriers

@router.get("/merchants")
async def get_merchants(
    current_user: dict = Depends(require_role([UserRole.ADMIN]))
):
    """Get all merchants with their profiles"""
    merchants = await db.merchant_profiles.find({}, {"_id": 0}).to_list(100)
    
    # Enrich with user data
    for merchant in merchants:
        user = await db.users.find_one(
            {"id": merchant["user_id"]},
            {"_id": 0, "full_name": 1, "email": 1, "phone": 1, "is_active": 1}
        )
        if user:
            merchant["user"] = user
    
    return merchants

@router.get("/analytics/orders")
async def get_order_analytics(
    days: int = 30,
    current_user: dict = Depends(require_role([UserRole.ADMIN]))
):
    """Get order analytics for last N days"""
    start_date = datetime.utcnow() - timedelta(days=days)
    
    # Orders by day
    pipeline = [
        {"$match": {"created_at": {"$gte": start_date}}},
        {
            "$group": {
                "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}},
                "count": {"$sum": 1},
                "revenue": {"$sum": "$quote.total_price"}
            }
        },
        {"$sort": {"_id": 1}}
    ]
    
    daily_stats = await db.orders.aggregate(pipeline).to_list(days)
    
    # Orders by status
    status_pipeline = [
        {"$match": {"created_at": {"$gte": start_date}}},
        {"$group": {"_id": "$status", "count": {"$sum": 1}}}
    ]
    
    status_stats = await db.orders.aggregate(status_pipeline).to_list(10)
    
    return {
        "daily": daily_stats,
        "by_status": status_stats,
        "period_days": days
    }

@router.get("/analytics/couriers")
async def get_courier_analytics(
    current_user: dict = Depends(require_role([UserRole.ADMIN]))
):
    """Get courier performance analytics"""
    # Top couriers by deliveries
    top_couriers = await db.courier_profiles.find(
        {},
        {"_id": 0}
    ).sort("total_deliveries", -1).limit(10).to_list(10)
    
    # Enrich with user names
    for courier in top_couriers:
        user = await db.users.find_one(
            {"id": courier["user_id"]},
            {"_id": 0, "full_name": 1}
        )
        if user:
            courier["name"] = user["full_name"]
    
    return {
        "top_performers": top_couriers
    }

@router.post("/pricing/surge")
async def update_surge_pricing(
    zone: str,
    multiplier: float,
    duration_minutes: int,
    current_user: dict = Depends(require_role([UserRole.ADMIN]))
):
    """Set surge pricing for a zone (mock - would be real-time)"""
    # This would update a pricing configuration in the database
    pricing_id = str(uuid.uuid4())
    pricing_config = {
        "id": pricing_id,
        "zone": zone,
        "surge_multiplier": multiplier,
        "start_time": datetime.utcnow(),
        "end_time": datetime.utcnow() + timedelta(minutes=duration_minutes),
        "created_by": current_user["sub"],
        "created_at": datetime.utcnow()
    }
    
    await db.pricing_config.insert_one(pricing_config)
    
    return {"message": "Surge pricing updated", "config": pricing_config}
