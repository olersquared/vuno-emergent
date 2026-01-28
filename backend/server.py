from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from typing import List, Optional
import uuid
from datetime import datetime, timedelta

from models import (
    UserCreate, UserLogin, User, Token, OTPRequest, OTPVerify, PasswordReset,
    UserRole, CustomerProfile, CourierProfile, MerchantProfile,
    OrderCreate, Order, OrderStatus, PriceQuote, Location,
    PaymentCreate, Payment, RatingCreate, KYCStatus, CourierStatus
)
from auth import (
    get_password_hash, verify_password, create_access_token,
    generate_otp, store_otp, verify_otp, get_current_user, require_role
)

# Import route modules
import order_routes
import admin_routes
import courier_routes

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ.get('DB_NAME', 'vuno_delivery')]

# Inject db into route modules
order_routes.set_db(db)
admin_routes.set_db(db)
courier_routes.set_db(db)

# Create the main app without a prefix
app = FastAPI(title="VunoDelivery API", version="1.0.0")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ============= AUTHENTICATION ROUTES =============

@api_router.post("/auth/register", response_model=Token)
async def register(user_data: UserCreate):
    """Register a new user with email/phone and password"""
    # Check if user already exists
    identifier = user_data.email if user_data.email else user_data.phone
    existing_user = await db.users.find_one({
        "$or": [
            {"email": user_data.email} if user_data.email else {},
            {"phone": user_data.phone} if user_data.phone else {}
        ]
    })
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email or phone already exists"
        )
    
    # Create user
    user_id = str(uuid.uuid4())
    user_dict = {
        "id": user_id,
        "email": user_data.email,
        "phone": user_data.phone,
        "full_name": user_data.full_name,
        "role": user_data.role,
        "hashed_password": get_password_hash(user_data.password),
        "is_active": True,
        "is_verified": False,
        "kyc_status": KYCStatus.PENDING,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    }
    
    await db.users.insert_one(user_dict)
    
    # Create role-specific profile
    if user_data.role == UserRole.CUSTOMER:
        await db.customer_profiles.insert_one({
            "user_id": user_id,
            "addresses": [],
            "favorite_merchants": [],
            "payment_methods": [],
            "created_at": datetime.utcnow()
        })
    elif user_data.role == UserRole.COURIER:
        await db.courier_profiles.insert_one({
            "user_id": user_id,
            "vehicle_type": "bike",
            "status": CourierStatus.OFFLINE,
            "rating": 0.0,
            "total_deliveries": 0,
            "availability_zones": [],
            "created_at": datetime.utcnow()
        })
    elif user_data.role == UserRole.MERCHANT:
        await db.merchant_profiles.insert_one({
            "user_id": user_id,
            "business_name": user_data.full_name,
            "business_type": "general",
            "business_address": {},
            "operating_hours": {},
            "rating": 0.0,
            "total_orders": 0,
            "created_at": datetime.utcnow()
        })
    
    # Generate OTP for verification
    otp = generate_otp()
    store_otp(identifier, otp, "verification")
    logger.info(f"OTP for {identifier}: {otp}")  # Mock SMS/Email - log only
    
    # Create access token
    access_token = create_access_token(data={
        "sub": user_id,
        "email": user_data.email,
        "phone": user_data.phone,
        "role": user_data.role
    })
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user_id,
            "email": user_data.email,
            "phone": user_data.phone,
            "full_name": user_data.full_name,
            "role": user_data.role,
            "is_verified": False
        }
    }

@api_router.post("/auth/login", response_model=Token)
async def login(credentials: UserLogin):
    """Login with email/phone and password"""
    # Find user by email or phone
    user = await db.users.find_one({
        "$or": [
            {"email": credentials.identifier},
            {"phone": credentials.identifier}
        ]
    })
    
    if not user or not verify_password(credentials.password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email/phone or password"
        )
    
    if not user["is_active"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive"
        )
    
    # Create access token
    access_token = create_access_token(data={
        "sub": user["id"],
        "email": user.get("email"),
        "phone": user.get("phone"),
        "role": user["role"]
    })
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user["id"],
            "email": user.get("email"),
            "phone": user.get("phone"),
            "full_name": user["full_name"],
            "role": user["role"],
            "is_verified": user["is_verified"],
            "profile_image": user.get("profile_image")
        }
    }

@api_router.post("/auth/request-otp")
async def request_otp(request: OTPRequest):
    """Request OTP for login/registration/password reset"""
    # Check if user exists
    user = await db.users.find_one({
        "$or": [
            {"email": request.identifier},
            {"phone": request.identifier}
        ]
    })
    
    if request.purpose in ["login", "reset"] and not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Generate and store OTP
    otp = generate_otp()
    store_otp(request.identifier, otp, request.purpose)
    
    # Mock SMS/Email sending - in production, integrate with Twilio/SendGrid
    logger.info(f"OTP for {request.identifier} ({request.purpose}): {otp}")
    
    return {
        "message": "OTP sent successfully",
        "mock_otp": otp  # Remove in production
    }

@api_router.post("/auth/verify-otp", response_model=Token)
async def verify_otp_endpoint(request: OTPVerify):
    """Verify OTP and return access token"""
    if not verify_otp(request.identifier, request.otp, request.purpose):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired OTP"
        )
    
    # Find user
    user = await db.users.find_one({
        "$or": [
            {"email": request.identifier},
            {"phone": request.identifier}
        ]
    })
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Update verification status
    if request.purpose == "verification":
        await db.users.update_one(
            {"id": user["id"]},
            {"$set": {"is_verified": True, "updated_at": datetime.utcnow()}}
        )
        user["is_verified"] = True
    
    # Create access token
    access_token = create_access_token(data={
        "sub": user["id"],
        "email": user.get("email"),
        "phone": user.get("phone"),
        "role": user["role"]
    })
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user["id"],
            "email": user.get("email"),
            "phone": user.get("phone"),
            "full_name": user["full_name"],
            "role": user["role"],
            "is_verified": user["is_verified"],
            "profile_image": user.get("profile_image")
        }
    }

@api_router.post("/auth/reset-password")
async def reset_password(request: PasswordReset):
    """Reset password with OTP verification"""
    if not verify_otp(request.identifier, request.otp, "reset"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired OTP"
        )
    
    # Find and update user password
    user = await db.users.find_one({
        "$or": [
            {"email": request.identifier},
            {"phone": request.identifier}
        ]
    })
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    await db.users.update_one(
        {"id": user["id"]},
        {"$set": {
            "hashed_password": get_password_hash(request.new_password),
            "updated_at": datetime.utcnow()
        }}
    )
    
    return {"message": "Password reset successfully"}

@api_router.get("/auth/me")
async def get_current_user_info(current_user: dict = Depends(get_current_user)):
    """Get current user information"""
    user = await db.users.find_one({"id": current_user["sub"]})
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Get role-specific profile
    profile = None
    if user["role"] == UserRole.CUSTOMER:
        profile = await db.customer_profiles.find_one({"user_id": user["id"]}, {"_id": 0})
    elif user["role"] == UserRole.COURIER:
        profile = await db.courier_profiles.find_one({"user_id": user["id"]}, {"_id": 0})
    elif user["role"] == UserRole.MERCHANT:
        profile = await db.merchant_profiles.find_one({"user_id": user["id"]}, {"_id": 0})
    
    return {
        "id": user["id"],
        "email": user.get("email"),
        "phone": user.get("phone"),
        "full_name": user["full_name"],
        "role": user["role"],
        "is_verified": user["is_verified"],
        "kyc_status": user["kyc_status"],
        "profile_image": user.get("profile_image"),
        "profile": profile
    }

@api_router.put("/auth/profile")
async def update_profile(
    profile_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update user profile"""
    user_id = current_user["sub"]
    
    # Update user basic info
    update_fields = {}
    if "full_name" in profile_data:
        update_fields["full_name"] = profile_data["full_name"]
    if "profile_image" in profile_data:
        update_fields["profile_image"] = profile_data["profile_image"]
    
    if update_fields:
        update_fields["updated_at"] = datetime.utcnow()
        await db.users.update_one(
            {"id": user_id},
            {"$set": update_fields}
        )
    
    # Update role-specific profile
    role = current_user["role"]
    if role == UserRole.COURIER and "courier_data" in profile_data:
        await db.courier_profiles.update_one(
            {"user_id": user_id},
            {"$set": profile_data["courier_data"]},
            upsert=True
        )
    elif role == UserRole.MERCHANT and "merchant_data" in profile_data:
        await db.merchant_profiles.update_one(
            {"user_id": user_id},
            {"$set": profile_data["merchant_data"]},
            upsert=True
        )
    elif role == UserRole.CUSTOMER and "customer_data" in profile_data:
        await db.customer_profiles.update_one(
            {"user_id": user_id},
            {"$set": profile_data["customer_data"]},
            upsert=True
        )
    
    return {"message": "Profile updated successfully"}

# ============= HEALTH CHECK =============

@api_router.get("/")
async def root():
    return {
        "message": "VunoDelivery API",
        "version": "1.0.0",
        "status": "running"
    }

@api_router.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat()
    }

# Include the router in the main app
app.include_router(api_router)

# Include sub-routers
app.include_router(order_routes.router, prefix="/api")
app.include_router(admin_routes.router, prefix="/api")
app.include_router(courier_routes.router, prefix="/api")

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
