#!/usr/bin/env python3
"""
Debug authentication test to isolate the /auth/me endpoint issue
"""

import requests
import json

BASE_URL = "https://swiftdeliver-4.preview.emergentagent.com/api"

def test_auth_me_endpoint():
    """Test the /auth/me endpoint specifically"""
    
    # First, register a new user to get a fresh token
    print("1. Registering a new user...")
    import time
    timestamp = str(int(time.time()))
    register_data = {
        "email": f"debug{timestamp}@vunodelivery.com",
        "phone": f"+234812345{timestamp[-4:]}",
        "full_name": "Debug User",
        "role": "customer",
        "password": "DebugPass123!"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/auth/register", json=register_data, timeout=30)
        print(f"Registration status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            token = data.get("access_token")
            print(f"Got token: {token[:50]}...")
            
            # Now test the /auth/me endpoint
            print("\n2. Testing /auth/me endpoint...")
            headers = {"Authorization": f"Bearer {token}"}
            
            me_response = requests.get(f"{BASE_URL}/auth/me", headers=headers, timeout=30)
            print(f"/auth/me status: {me_response.status_code}")
            print(f"/auth/me response: {me_response.text}")
            
            if me_response.status_code != 200:
                print("ERROR: /auth/me endpoint failed!")
                return False
            else:
                print("SUCCESS: /auth/me endpoint working!")
                return True
        else:
            print(f"Registration failed: {response.text}")
            return False
            
    except Exception as e:
        print(f"Exception occurred: {str(e)}")
        return False

if __name__ == "__main__":
    success = test_auth_me_endpoint()
    print(f"\nTest result: {'PASS' if success else 'FAIL'}")