#!/usr/bin/env python3
"""
VunoDelivery Backend Authentication Testing Suite
Tests all authentication endpoints and flows
"""

import requests
import json
import time
from datetime import datetime
import base64

# Configuration
BASE_URL = "https://swiftdeliver-4.preview.emergentagent.com/api"
TIMEOUT = 30

class VunoDeliveryTester:
    def __init__(self):
        self.session = requests.Session()
        self.session.timeout = TIMEOUT
        self.test_results = []
        self.tokens = {}
        self.test_users = {}  # Store created users for reuse
        
        # Generate unique timestamp for this test run
        import time
        self.timestamp = str(int(time.time()))
        
    def log_result(self, test_name, success, message, details=None):
        """Log test result"""
        result = {
            "test": test_name,
            "success": success,
            "message": message,
            "timestamp": datetime.now().isoformat(),
            "details": details or {}
        }
        self.test_results.append(result)
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status}: {test_name} - {message}")
        if details and not success:
            print(f"   Details: {details}")
    
    def test_health_endpoints(self):
        """Test health check endpoints"""
        print("\n=== TESTING HEALTH ENDPOINTS ===")
        
        # Test GET /api/health
        try:
            response = self.session.get(f"{BASE_URL}/health")
            if response.status_code == 200:
                data = response.json()
                if "status" in data and data["status"] == "healthy":
                    self.log_result("Health Check", True, "Health endpoint working correctly", data)
                else:
                    self.log_result("Health Check", False, "Health endpoint returned unexpected data", data)
            else:
                self.log_result("Health Check", False, f"Health endpoint returned {response.status_code}", 
                              {"status_code": response.status_code, "response": response.text})
        except Exception as e:
            self.log_result("Health Check", False, f"Health endpoint failed with exception: {str(e)}")
        
        # Test GET /api/
        try:
            response = self.session.get(f"{BASE_URL}/")
            if response.status_code == 200:
                data = response.json()
                if "message" in data and "VunoDelivery" in data["message"]:
                    self.log_result("Root Endpoint", True, "Root endpoint working correctly", data)
                else:
                    self.log_result("Root Endpoint", False, "Root endpoint returned unexpected data", data)
            else:
                self.log_result("Root Endpoint", False, f"Root endpoint returned {response.status_code}", 
                              {"status_code": response.status_code, "response": response.text})
        except Exception as e:
            self.log_result("Root Endpoint", False, f"Root endpoint failed with exception: {str(e)}")
    
    def test_user_registration(self):
        """Test user registration for different roles"""
        print("\n=== TESTING USER REGISTRATION ===")
        
        # Test data for different user types using shared timestamp
        test_users = [
            {
                "role": "customer",
                "email": f"customer{self.timestamp}@vunodelivery.com",
                "phone": f"+234812345{self.timestamp[-4:]}",
                "full_name": "John Customer",
                "password": "SecurePass123!"
            },
            {
                "role": "courier",
                "email": f"courier{self.timestamp}@vunodelivery.com", 
                "phone": f"+234812346{self.timestamp[-4:]}",
                "full_name": "Mike Courier",
                "password": "SecurePass123!"
            },
            {
                "role": "merchant",
                "email": f"merchant{self.timestamp}@vunodelivery.com",
                "phone": f"+234812347{self.timestamp[-4:]}",
                "full_name": "Sarah Merchant",
                "password": "SecurePass123!"
            }
        ]
        
        for user_data in test_users:
            try:
                response = self.session.post(f"{BASE_URL}/auth/register", json=user_data)
                
                if response.status_code == 200:
                    data = response.json()
                    if "access_token" in data and "user" in data:
                        # Store token for later tests
                        self.tokens[user_data["role"]] = data["access_token"]
                        # Store user data for later tests
                        self.test_users[user_data["role"]] = user_data
                        self.log_result(f"Register {user_data['role'].title()}", True, 
                                      f"Successfully registered {user_data['role']} user", 
                                      {"user_id": data["user"]["id"], "role": data["user"]["role"]})
                    else:
                        self.log_result(f"Register {user_data['role'].title()}", False, 
                                      "Registration response missing required fields", data)
                else:
                    self.log_result(f"Register {user_data['role'].title()}", False, 
                                  f"Registration failed with status {response.status_code}", 
                                  {"status_code": response.status_code, "response": response.text})
            except Exception as e:
                self.log_result(f"Register {user_data['role'].title()}", False, 
                              f"Registration failed with exception: {str(e)}")
        
        # Test validation - missing fields
        try:
            invalid_data = {"email": "test@test.com"}  # Missing required fields
            response = self.session.post(f"{BASE_URL}/auth/register", json=invalid_data)
            
            if response.status_code == 422:  # Validation error expected
                self.log_result("Registration Validation", True, "Validation correctly rejected incomplete data")
            else:
                self.log_result("Registration Validation", False, 
                              f"Expected validation error but got {response.status_code}")
        except Exception as e:
            self.log_result("Registration Validation", False, f"Validation test failed: {str(e)}")
        
        # Test duplicate user registration
        try:
            duplicate_data = test_users[0].copy()  # Try to register same customer again
            response = self.session.post(f"{BASE_URL}/auth/register", json=duplicate_data)
            
            if response.status_code == 400:  # Duplicate user error expected
                self.log_result("Duplicate User Registration", True, "Correctly rejected duplicate user registration")
            else:
                self.log_result("Duplicate User Registration", False, 
                              f"Expected 400 error but got {response.status_code}")
        except Exception as e:
            self.log_result("Duplicate User Registration", False, f"Duplicate test failed: {str(e)}")
    
    def test_user_login(self):
        """Test user login functionality"""
        print("\n=== TESTING USER LOGIN ===")
        
        # Use the customer user created in registration test
        customer_email = None
        customer_phone = None
        for result in self.test_results:
            if result["test"] == "Register Customer" and result["success"]:
                # Extract email from the test (we know the pattern)
                import time
                timestamp = str(int(time.time()))
                customer_email = f"customer{timestamp}@vunodelivery.com"
                customer_phone = f"+234812345{timestamp[-4:]}"
                break
        
        if not customer_email:
            # If no customer was registered, use a known existing one
            customer_email = "customer@vunodelivery.com"
            customer_phone = "+2348123456789"
        
        # Test valid login
        login_data = {
            "identifier": customer_email,
            "password": "SecurePass123!"
        }
        
        try:
            response = self.session.post(f"{BASE_URL}/auth/login", json=login_data)
            
            if response.status_code == 200:
                data = response.json()
                if "access_token" in data and "user" in data:
                    self.tokens["login_customer"] = data["access_token"]
                    self.log_result("Valid Login", True, "Successfully logged in with valid credentials", 
                                  {"user_id": data["user"]["id"]})
                else:
                    self.log_result("Valid Login", False, "Login response missing required fields", data)
            else:
                self.log_result("Valid Login", False, f"Login failed with status {response.status_code}", 
                              {"status_code": response.status_code, "response": response.text})
        except Exception as e:
            self.log_result("Valid Login", False, f"Login failed with exception: {str(e)}")
        
        # Test login with phone number
        phone_login_data = {
            "identifier": customer_phone,
            "password": "SecurePass123!"
        }
        
        try:
            response = self.session.post(f"{BASE_URL}/auth/login", json=phone_login_data)
            
            if response.status_code == 200:
                data = response.json()
                if "access_token" in data:
                    self.log_result("Phone Login", True, "Successfully logged in with phone number")
                else:
                    self.log_result("Phone Login", False, "Phone login response missing token", data)
            else:
                self.log_result("Phone Login", False, f"Phone login failed with status {response.status_code}")
        except Exception as e:
            self.log_result("Phone Login", False, f"Phone login failed with exception: {str(e)}")
        
        # Test invalid credentials
        invalid_login_data = {
            "identifier": "customer@vunodelivery.com",
            "password": "WrongPassword123!"
        }
        
        try:
            response = self.session.post(f"{BASE_URL}/auth/login", json=invalid_login_data)
            
            if response.status_code == 401:  # Unauthorized expected
                self.log_result("Invalid Login", True, "Correctly rejected invalid credentials")
            else:
                self.log_result("Invalid Login", False, 
                              f"Expected 401 error but got {response.status_code}")
        except Exception as e:
            self.log_result("Invalid Login", False, f"Invalid login test failed: {str(e)}")
    
    def test_otp_flow(self):
        """Test OTP request and verification flow"""
        print("\n=== TESTING OTP FLOW ===")
        
        # Use the customer user created in registration test
        customer_email = None
        for result in self.test_results:
            if result["test"] == "Register Customer" and result["success"]:
                # Extract email from the test (we know the pattern)
                import time
                timestamp = str(int(time.time()))
                customer_email = f"customer{timestamp}@vunodelivery.com"
                break
        
        if not customer_email:
            # If no customer was registered, use a known existing one
            customer_email = "customer@vunodelivery.com"
        
        # Test OTP request
        otp_request_data = {
            "identifier": customer_email,
            "purpose": "verification"
        }
        
        try:
            response = self.session.post(f"{BASE_URL}/auth/request-otp", json=otp_request_data)
            
            if response.status_code == 200:
                data = response.json()
                if "message" in data and "mock_otp" in data:
                    mock_otp = data["mock_otp"]
                    self.log_result("OTP Request", True, "Successfully requested OTP", 
                                  {"mock_otp": mock_otp})
                    
                    # Test OTP verification with correct OTP
                    otp_verify_data = {
                        "identifier": customer_email,
                        "otp": mock_otp,
                        "purpose": "verification"
                    }
                    
                    verify_response = self.session.post(f"{BASE_URL}/auth/verify-otp", json=otp_verify_data)
                    
                    if verify_response.status_code == 200:
                        verify_data = verify_response.json()
                        if "access_token" in verify_data:
                            self.log_result("OTP Verification", True, "Successfully verified OTP")
                        else:
                            self.log_result("OTP Verification", False, "OTP verification missing token", verify_data)
                    else:
                        self.log_result("OTP Verification", False, 
                                      f"OTP verification failed with status {verify_response.status_code}")
                else:
                    self.log_result("OTP Request", False, "OTP request response missing required fields", data)
            else:
                self.log_result("OTP Request", False, f"OTP request failed with status {response.status_code}")
        except Exception as e:
            self.log_result("OTP Request", False, f"OTP request failed with exception: {str(e)}")
        
        # Test invalid OTP
        try:
            invalid_otp_data = {
                "identifier": customer_email,
                "otp": "000000",  # Invalid OTP
                "purpose": "verification"
            }
            
            response = self.session.post(f"{BASE_URL}/auth/verify-otp", json=invalid_otp_data)
            
            if response.status_code == 401:  # Unauthorized expected
                self.log_result("Invalid OTP", True, "Correctly rejected invalid OTP")
            else:
                self.log_result("Invalid OTP", False, 
                              f"Expected 401 error but got {response.status_code}")
        except Exception as e:
            self.log_result("Invalid OTP", False, f"Invalid OTP test failed: {str(e)}")
        
        # Test OTP for non-existent user
        try:
            nonexistent_otp_data = {
                "identifier": "nonexistent@vunodelivery.com",
                "purpose": "login"
            }
            
            response = self.session.post(f"{BASE_URL}/auth/request-otp", json=nonexistent_otp_data)
            
            if response.status_code == 404:  # Not found expected
                self.log_result("OTP Non-existent User", True, "Correctly rejected OTP for non-existent user")
            else:
                self.log_result("OTP Non-existent User", False, 
                              f"Expected 404 error but got {response.status_code}")
        except Exception as e:
            self.log_result("OTP Non-existent User", False, f"Non-existent user OTP test failed: {str(e)}")
    
    def test_protected_routes(self):
        """Test protected routes with different token scenarios"""
        print("\n=== TESTING PROTECTED ROUTES ===")
        
        # Test with valid token
        if "customer" in self.tokens:
            headers = {"Authorization": f"Bearer {self.tokens['customer']}"}
            
            try:
                response = self.session.get(f"{BASE_URL}/auth/me", headers=headers)
                
                if response.status_code == 200:
                    data = response.json()
                    if "id" in data and "role" in data:
                        self.log_result("Protected Route Valid Token", True, 
                                      "Successfully accessed protected route with valid token", 
                                      {"user_role": data["role"]})
                    else:
                        self.log_result("Protected Route Valid Token", False, 
                                      "Protected route response missing required fields", data)
                else:
                    self.log_result("Protected Route Valid Token", False, 
                                  f"Protected route failed with status {response.status_code}")
            except Exception as e:
                self.log_result("Protected Route Valid Token", False, 
                              f"Protected route test failed: {str(e)}")
        else:
            self.log_result("Protected Route Valid Token", False, "No valid token available for testing")
        
        # Test without token
        try:
            response = self.session.get(f"{BASE_URL}/auth/me")
            
            if response.status_code == 403:  # Forbidden expected
                self.log_result("Protected Route No Token", True, "Correctly rejected request without token")
            else:
                self.log_result("Protected Route No Token", False, 
                              f"Expected 403 error but got {response.status_code}")
        except Exception as e:
            self.log_result("Protected Route No Token", False, f"No token test failed: {str(e)}")
        
        # Test with invalid token
        try:
            invalid_headers = {"Authorization": "Bearer invalid_token_12345"}
            response = self.session.get(f"{BASE_URL}/auth/me", headers=invalid_headers)
            
            if response.status_code == 401:  # Unauthorized expected
                self.log_result("Protected Route Invalid Token", True, "Correctly rejected invalid token")
            else:
                self.log_result("Protected Route Invalid Token", False, 
                              f"Expected 401 error but got {response.status_code}")
        except Exception as e:
            self.log_result("Protected Route Invalid Token", False, f"Invalid token test failed: {str(e)}")
    
    def test_profile_update(self):
        """Test profile update functionality"""
        print("\n=== TESTING PROFILE UPDATE ===")
        
        if "customer" in self.tokens:
            headers = {"Authorization": f"Bearer {self.tokens['customer']}"}
            
            # Test basic profile update
            profile_data = {
                "full_name": "John Updated Customer",
                "profile_image": "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQEAYABgAAD/2wBDAAEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQH/2wBDAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQH/wAARCAABAAEDASIAAhEBAxEB/8QAFQABAQAAAAAAAAAAAAAAAAAAAAv/xAAUEAEAAAAAAAAAAAAAAAAAAAAA/8QAFQEBAQAAAAAAAAAAAAAAAAAAAAX/xAAUEQEAAAAAAAAAAAAAAAAAAAAA/9oADAMBAAIRAxEAPwA/8A"
            }
            
            try:
                response = self.session.put(f"{BASE_URL}/auth/profile", json=profile_data, headers=headers)
                
                if response.status_code == 200:
                    data = response.json()
                    if "message" in data:
                        self.log_result("Profile Update", True, "Successfully updated profile")
                        
                        # Verify the update by getting current user info
                        verify_response = self.session.get(f"{BASE_URL}/auth/me", headers=headers)
                        if verify_response.status_code == 200:
                            verify_data = verify_response.json()
                            if verify_data.get("full_name") == "John Updated Customer":
                                self.log_result("Profile Update Verification", True, 
                                              "Profile update verified successfully")
                            else:
                                self.log_result("Profile Update Verification", False, 
                                              "Profile update not reflected in user data")
                    else:
                        self.log_result("Profile Update", False, "Profile update response missing message", data)
                else:
                    self.log_result("Profile Update", False, 
                                  f"Profile update failed with status {response.status_code}")
            except Exception as e:
                self.log_result("Profile Update", False, f"Profile update failed: {str(e)}")
            
            # Test profile update without token
            try:
                response = self.session.put(f"{BASE_URL}/auth/profile", json=profile_data)
                
                if response.status_code == 403:  # Forbidden expected
                    self.log_result("Profile Update No Token", True, 
                                  "Correctly rejected profile update without token")
                else:
                    self.log_result("Profile Update No Token", False, 
                                  f"Expected 403 error but got {response.status_code}")
            except Exception as e:
                self.log_result("Profile Update No Token", False, 
                              f"Profile update no token test failed: {str(e)}")
        else:
            self.log_result("Profile Update", False, "No valid token available for testing")
    
    def run_all_tests(self):
        """Run all authentication tests"""
        print("🚀 Starting VunoDelivery Authentication Tests")
        print(f"🌐 Testing against: {BASE_URL}")
        print("=" * 60)
        
        start_time = time.time()
        
        # Run all test suites
        self.test_health_endpoints()
        self.test_user_registration()
        self.test_user_login()
        self.test_otp_flow()
        self.test_protected_routes()
        self.test_profile_update()
        
        end_time = time.time()
        
        # Generate summary
        self.generate_summary(end_time - start_time)
    
    def generate_summary(self, duration):
        """Generate test summary"""
        print("\n" + "=" * 60)
        print("📊 TEST SUMMARY")
        print("=" * 60)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results if result["success"])
        failed_tests = total_tests - passed_tests
        
        print(f"Total Tests: {total_tests}")
        print(f"✅ Passed: {passed_tests}")
        print(f"❌ Failed: {failed_tests}")
        print(f"⏱️  Duration: {duration:.2f} seconds")
        print(f"📈 Success Rate: {(passed_tests/total_tests*100):.1f}%")
        
        if failed_tests > 0:
            print("\n🔍 FAILED TESTS:")
            for result in self.test_results:
                if not result["success"]:
                    print(f"   ❌ {result['test']}: {result['message']}")
        
        print("\n🎯 CRITICAL ISSUES:")
        critical_issues = []
        
        # Check for critical authentication failures
        auth_tests = [r for r in self.test_results if "Register" in r["test"] or "Login" in r["test"]]
        if any(not r["success"] for r in auth_tests):
            critical_issues.append("Authentication system has failures")
        
        # Check for API connectivity issues
        health_tests = [r for r in self.test_results if "Health" in r["test"] or "Root" in r["test"]]
        if any(not r["success"] for r in health_tests):
            critical_issues.append("API connectivity issues detected")
        
        # Check for security issues
        security_tests = [r for r in self.test_results if "Protected" in r["test"] or "Invalid" in r["test"]]
        security_failures = [r for r in security_tests if not r["success"]]
        if security_failures:
            critical_issues.append("Security validation failures detected")
        
        if critical_issues:
            for issue in critical_issues:
                print(f"   🚨 {issue}")
        else:
            print("   ✅ No critical issues detected")
        
        return {
            "total": total_tests,
            "passed": passed_tests,
            "failed": failed_tests,
            "success_rate": passed_tests/total_tests*100,
            "duration": duration,
            "critical_issues": critical_issues,
            "results": self.test_results
        }

if __name__ == "__main__":
    tester = VunoDeliveryTester()
    summary = tester.run_all_tests()
    
    # Save detailed results to file
    with open("/app/test_results_detailed.json", "w") as f:
        json.dump(summary, f, indent=2, default=str)
    
    print(f"\n📄 Detailed results saved to: /app/test_results_detailed.json")