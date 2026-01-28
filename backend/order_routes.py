"""Order management routes"""
from fastapi import APIRouter, HTTPException, Depends, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from typing import List, Optional
from datetime import datetime
import uuid

from models import (
    OrderCreate, Order, OrderStatus, PriceQuote,
    UserRole, RatingCreate
)
from auth import get_current_user, require_role
from services import (
    calculate_distance, calculate_price_quote, generate_order_number,
    find_nearest_couriers
)

router = APIRouter(prefix="/orders", tags=["orders"])

# This will be injected from main server.py
db: Optional[AsyncIOMotorDatabase] = None

def set_db(database: AsyncIOMotorDatabase):
    global db
    db = database

@router.post("/quote", response_model=PriceQuote)
async def get_quote(
    pickup_lat: float,
    pickup_lng: float,
    dropoff_lat: float,
    dropoff_lng: float,
    current_user: dict = Depends(get_current_user)
):
    """Calculate price quote for delivery"""
    distance = calculate_distance(pickup_lat, pickup_lng, dropoff_lat, dropoff_lng)
    
    # Check for surge pricing (mock - would check real-time demand)
    surge_multiplier = 1.0
    hour = datetime.utcnow().hour
    if 7 <= hour <= 9 or 17 <= hour <= 19:  # Peak hours
        surge_multiplier = 1.5
    
    quote = calculate_price_quote(distance, surge_multiplier)
    return quote

@router.post("/", response_model=Order)
async def create_order(
    order_data: OrderCreate,
    current_user: dict = Depends(require_role([UserRole.CUSTOMER, UserRole.MERCHANT]))
):
    """Create a new delivery order"""
    # Calculate quote
    distance = calculate_distance(
        order_data.pickup.lat, order_data.pickup.lng,
        order_data.dropoff.lat, order_data.dropoff.lng
    )
    
    surge_multiplier = 1.0
    hour = datetime.utcnow().hour
    if 7 <= hour <= 9 or 17 <= hour <= 19:
        surge_multiplier = 1.5
    
    quote = calculate_price_quote(distance, surge_multiplier)
    
    # Create order
    order_id = str(uuid.uuid4())
    order_dict = {
        "id": order_id,
        "order_number": generate_order_number(),
        "customer_id": order_data.customer_id,
        "merchant_id": order_data.merchant_id,
        "pickup": order_data.pickup.dict(),
        "dropoff": order_data.dropoff.dict(),
        "package": order_data.package.dict(),
        "status": OrderStatus.PENDING,
        "quote": quote,
        "scheduled_time": order_data.scheduled_time,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    }
    
    await db.orders.insert_one(order_dict)
    return Order(**order_dict)

@router.get("/", response_model=List[Order])
async def get_orders(
    status: Optional[str] = None,
    limit: int = 50,
    current_user: dict = Depends(get_current_user)
):
    """Get orders based on user role"""
    query = {}
    
    # Filter based on role
    if current_user["role"] == UserRole.CUSTOMER:
        query["customer_id"] = current_user["sub"]
    elif current_user["role"] == UserRole.COURIER:
        # Show assigned orders or available orders
        query["$or"] = [
            {"courier_id": current_user["sub"]},
            {"status": OrderStatus.PENDING, "courier_id": None}
        ]
    elif current_user["role"] == UserRole.MERCHANT:
        query["merchant_id"] = current_user["sub"]
    # Admin sees all orders
    
    if status:
        query["status"] = status
    
    orders = await db.orders.find(query, {"_id": 0}).sort("created_at", -1).limit(limit).to_list(limit)
    return [Order(**order) for order in orders]

@router.get("/{order_id}", response_model=Order)
async def get_order(
    order_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get order details"""
    order = await db.orders.find_one({"id": order_id}, {"_id": 0})
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    # Check permissions
    if current_user["role"] not in [UserRole.ADMIN]:
        if current_user["role"] == UserRole.CUSTOMER and order["customer_id"] != current_user["sub"]:
            raise HTTPException(status_code=403, detail="Not authorized")
        elif current_user["role"] == UserRole.COURIER and order.get("courier_id") != current_user["sub"]:
            raise HTTPException(status_code=403, detail="Not authorized")
        elif current_user["role"] == UserRole.MERCHANT and order.get("merchant_id") != current_user["sub"]:
            raise HTTPException(status_code=403, detail="Not authorized")
    
    return Order(**order)

@router.put("/{order_id}/assign")
async def assign_courier(
    order_id: str,
    courier_id: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """Assign courier to order (auto or manual)"""
    order = await db.orders.find_one({"id": order_id})
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if order["status"] != OrderStatus.PENDING:
        raise HTTPException(status_code=400, detail="Order is not in pending status")
    
    # Auto-assign if courier_id not provided (admin/system)
    if not courier_id:
        # Find available couriers (simplified - would use real-time location)
        available_couriers = await db.courier_profiles.find(
            {"status": "available"},
            {"_id": 0, "user_id": 1}
        ).limit(1).to_list(1)
        
        if not available_couriers:
            raise HTTPException(status_code=404, detail="No available couriers")
        
        courier_id = available_couriers[0]["user_id"]
    
    # Update order
    await db.orders.update_one(
        {"id": order_id},
        {"$set": {
            "courier_id": courier_id,
            "status": OrderStatus.ASSIGNED,
            "updated_at": datetime.utcnow()
        }}
    )
    
    # Update courier status
    await db.courier_profiles.update_one(
        {"user_id": courier_id},
        {"$set": {"status": "busy"}}
    )
    
    return {"message": "Courier assigned successfully", "courier_id": courier_id}

@router.put("/{order_id}/status")
async def update_order_status(
    order_id: str,
    new_status: OrderStatus,
    current_user: dict = Depends(get_current_user)
):
    """Update order status"""
    order = await db.orders.find_one({"id": order_id})
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    # Check permissions
    if current_user["role"] == UserRole.COURIER:
        if order.get("courier_id") != current_user["sub"]:
            raise HTTPException(status_code=403, detail="Not authorized")
    elif current_user["role"] not in [UserRole.ADMIN]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    update_data = {
        "status": new_status,
        "updated_at": datetime.utcnow()
    }
    
    # Update timestamps based on status
    if new_status == OrderStatus.PICKUP:
        update_data["pickup_time"] = datetime.utcnow()
    elif new_status == OrderStatus.DELIVERED:
        update_data["delivery_time"] = datetime.utcnow()
        # Update courier status back to available
        if order.get("courier_id"):
            await db.courier_profiles.update_one(
                {"user_id": order["courier_id"]},
                {
                    "$set": {"status": "available"},
                    "$inc": {"total_deliveries": 1}
                }
            )
    
    await db.orders.update_one({"id": order_id}, {"$set": update_data})
    
    return {"message": "Order status updated", "status": new_status}

@router.post("/{order_id}/cancel")
async def cancel_order(
    order_id: str,
    reason: str,
    current_user: dict = Depends(get_current_user)
):
    """Cancel an order"""
    order = await db.orders.find_one({"id": order_id})
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    # Check permissions
    if current_user["role"] == UserRole.CUSTOMER and order["customer_id"] != current_user["sub"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    if order["status"] in [OrderStatus.DELIVERED, OrderStatus.CANCELLED]:
        raise HTTPException(status_code=400, detail="Cannot cancel this order")
    
    await db.orders.update_one(
        {"id": order_id},
        {"$set": {
            "status": OrderStatus.CANCELLED,
            "cancellation_reason": reason,
            "updated_at": datetime.utcnow()
        }}
    )
    
    # Free up courier if assigned
    if order.get("courier_id"):
        await db.courier_profiles.update_one(
            {"user_id": order["courier_id"]},
            {"$set": {"status": "available"}}
        )
    
    return {"message": "Order cancelled successfully"}

@router.post("/{order_id}/rate", response_model=dict)
async def rate_order(
    order_id: str,
    rating_data: RatingCreate,
    current_user: dict = Depends(require_role([UserRole.CUSTOMER]))
):
    """Rate completed order"""
    order = await db.orders.find_one({"id": order_id})
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if order["customer_id"] != current_user["sub"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    if order["status"] != OrderStatus.DELIVERED:
        raise HTTPException(status_code=400, detail="Can only rate delivered orders")
    
    if order.get("rating"):
        raise HTTPException(status_code=400, detail="Order already rated")
    
    # Update order with rating
    await db.orders.update_one(
        {"id": order_id},
        {"$set": {
            "rating": rating_data.rating,
            "review": rating_data.review,
            "updated_at": datetime.utcnow()
        }}
    )
    
    # Update courier rating
    if order.get("courier_id"):
        courier_profile = await db.courier_profiles.find_one({"user_id": order["courier_id"]})
        if courier_profile:
            total_deliveries = courier_profile.get("total_deliveries", 0)
            current_rating = courier_profile.get("rating", 0)
            new_rating = ((current_rating * (total_deliveries - 1)) + rating_data.rating) / total_deliveries
            
            await db.courier_profiles.update_one(
                {"user_id": order["courier_id"]},
                {"$set": {"rating": round(new_rating, 2)}}
            )
    
    return {"message": "Rating submitted successfully"}
