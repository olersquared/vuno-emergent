from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

class UserRole(str, Enum):
    CUSTOMER = "customer"
    COURIER = "courier"
    MERCHANT = "merchant"
    ADMIN = "admin"

class OrderStatus(str, Enum):
    PENDING = "pending"
    QUOTED = "quoted"
    PAYMENT_AUTHORIZED = "payment_authorized"
    ASSIGNED = "assigned"
    PICKUP = "pickup"
    EN_ROUTE = "en_route"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    FAILED = "failed"

class KYCStatus(str, Enum):
    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"

class CourierStatus(str, Enum):
    AVAILABLE = "available"
    BUSY = "busy"
    OFFLINE = "offline"

# User Models
class UserBase(BaseModel):
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    full_name: str
    role: UserRole

class UserCreate(UserBase):
    password: str
    
class UserLogin(BaseModel):
    identifier: str  # email or phone
    password: str

class OTPRequest(BaseModel):
    identifier: str  # email or phone
    purpose: str = "login"  # login, register, reset

class OTPVerify(BaseModel):
    identifier: str
    otp: str
    purpose: str = "login"

class User(UserBase):
    id: str
    hashed_password: str
    is_active: bool = True
    is_verified: bool = False
    kyc_status: KYCStatus = KYCStatus.PENDING
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    profile_image: Optional[str] = None  # base64 image
    
    class Config:
        from_attributes = True

# Profile Models
class CustomerProfile(BaseModel):
    user_id: str
    addresses: List[Dict[str, Any]] = []
    favorite_merchants: List[str] = []
    payment_methods: List[Dict[str, Any]] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)

class CourierProfile(BaseModel):
    user_id: str
    vehicle_type: str  # bike, car, van
    vehicle_number: Optional[str] = None
    license_number: Optional[str] = None
    license_image: Optional[str] = None  # base64
    vehicle_image: Optional[str] = None  # base64
    current_location: Optional[Dict[str, float]] = None  # {lat, lng}
    status: CourierStatus = CourierStatus.OFFLINE
    rating: float = 0.0
    total_deliveries: int = 0
    availability_zones: List[str] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)

class MerchantProfile(BaseModel):
    user_id: str
    business_name: str
    business_type: str
    business_address: Dict[str, Any]
    business_license: Optional[str] = None  # base64
    business_image: Optional[str] = None  # base64
    operating_hours: Dict[str, Any] = {}
    rating: float = 0.0
    total_orders: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)

# Order Models
class Location(BaseModel):
    address: str
    lat: float
    lng: float
    contact_name: Optional[str] = None
    contact_phone: Optional[str] = None
    instructions: Optional[str] = None

class Package(BaseModel):
    description: str
    weight: Optional[float] = None  # kg
    dimensions: Optional[Dict[str, float]] = None  # length, width, height in cm
    fragile: bool = False
    value: Optional[float] = None

class OrderCreate(BaseModel):
    customer_id: str
    pickup: Location
    dropoff: Location
    package: Package
    scheduled_time: Optional[datetime] = None
    merchant_id: Optional[str] = None

class PriceQuote(BaseModel):
    base_price: float
    distance_charge: float
    surge_multiplier: float = 1.0
    discount: float = 0.0
    total_price: float
    estimated_time: int  # minutes
    distance: float  # km

class Order(BaseModel):
    id: str
    order_number: str
    customer_id: str
    courier_id: Optional[str] = None
    merchant_id: Optional[str] = None
    pickup: Location
    dropoff: Location
    package: Package
    status: OrderStatus = OrderStatus.PENDING
    quote: Optional[PriceQuote] = None
    scheduled_time: Optional[datetime] = None
    pickup_time: Optional[datetime] = None
    delivery_time: Optional[datetime] = None
    payment_id: Optional[str] = None
    rating: Optional[int] = None
    review: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

# Payment Models
class PaymentCreate(BaseModel):
    order_id: str
    amount: float
    currency: str = "NGN"
    
class Payment(BaseModel):
    id: str
    order_id: str
    amount: float
    currency: str
    status: str  # pending, authorized, captured, failed, refunded
    payment_method: Optional[str] = None
    transaction_id: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

# Rating Models
class RatingCreate(BaseModel):
    order_id: str
    rating: int  # 1-5
    review: Optional[str] = None
    
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: Dict[str, Any]

class PasswordReset(BaseModel):
    identifier: str
    otp: str
    new_password: str
