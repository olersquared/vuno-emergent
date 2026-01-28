"""Business logic and helper functions"""
import math
from datetime import datetime, timedelta
from typing import Optional, List, Dict
import random

def calculate_distance(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Calculate distance between two points using Haversine formula (in km)"""
    R = 6371  # Earth's radius in km
    
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    
    a = math.sin(dlat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlng/2)**2
    c = 2 * math.asin(math.sqrt(a))
    
    return R * c

def calculate_price_quote(distance: float, surge_multiplier: float = 1.0) -> Dict:
    """Calculate price quote based on distance"""
    # Base pricing
    base_price = 500  # NGN
    price_per_km = 100  # NGN per km
    
    # Calculate charges
    distance_charge = distance * price_per_km
    subtotal = base_price + distance_charge
    total = subtotal * surge_multiplier
    
    # Estimate time (assuming 30 km/h average speed)
    estimated_time = int((distance / 30) * 60)  # minutes
    if estimated_time < 15:
        estimated_time = 15  # minimum 15 minutes
    
    return {
        "base_price": base_price,
        "distance_charge": round(distance_charge, 2),
        "surge_multiplier": surge_multiplier,
        "discount": 0.0,
        "total_price": round(total, 2),
        "estimated_time": estimated_time,
        "distance": round(distance, 2)
    }

def generate_order_number() -> str:
    """Generate unique order number"""
    timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
    random_suffix = str(random.randint(1000, 9999))
    return f"VD{timestamp}{random_suffix}"

def find_nearest_couriers(pickup_location: Dict, max_distance: float = 10) -> List[str]:
    """Find couriers within max_distance km from pickup location (mock for now)"""
    # This would query the database for available couriers near the pickup location
    # For now, return empty list (to be implemented with real courier locations)
    return []

def get_courier_eta(courier_location: Dict, destination: Dict) -> int:
    """Calculate ETA from courier to destination in minutes"""
    distance = calculate_distance(
        courier_location["lat"], courier_location["lng"],
        destination["lat"], destination["lng"]
    )
    # Assuming 30 km/h average speed
    eta = int((distance / 30) * 60)
    return max(eta, 5)  # minimum 5 minutes

def calculate_courier_earnings(order_amount: float) -> float:
    """Calculate courier earnings from order (70% of order amount)"""
    return round(order_amount * 0.7, 2)

def calculate_platform_fee(order_amount: float) -> float:
    """Calculate platform fee (30% of order amount)"""
    return round(order_amount * 0.3, 2)
