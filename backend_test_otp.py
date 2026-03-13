#!/usr/bin/env python3
"""
Backend API Testing for OTP Email Verification Feature
Testing specific OTP endpoints and verified user login
"""

import requests
import sys
import time
from datetime import datetime

class OTPBackendTester:
    def __init__(self, base_url="https://services-integration.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_base = f"{base_url}/api"
        self.token = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log(self, message, level="INFO"):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] {level}: {message}")

    def run_test(self, name, method, endpoint, expected_status, data=None, auth_required=False):
        """Run a single API test"""
        url = f"{self.api_base}/{endpoint}"
        headers = {'Content-Type': 'application/json'}
        
        if auth_required and self.token:
            headers['Authorization'] = f'Bearer {self.token}'

        self.tests_run += 1
        self.log(f"Testing {name}...")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=15)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=15)

            success = response.status_code == expected_status
            
            result = {
                'test_name': name,
                'endpoint': endpoint,
                'method': method,
                'expected_status': expected_status,
                'actual_status': response.status_code,
                'success': success,
                'response_data': None
            }

            if success:
                self.tests_passed += 1
                self.log(f"✅ {name} - Status: {response.status_code}")
                try:
                    result['response_data'] = response.json()
                except:
                    result['response_data'] = response.text
            else:
                self.log(f"❌ {name} - Expected {expected_status}, got {response.status_code}")
                self.log(f"Response: {response.text}")

            self.test_results.append(result)
            return success, result.get('response_data', {})

        except Exception as e:
            self.log(f"❌ {name} - Error: {str(e)}")
            result = {
                'test_name': name,
                'endpoint': endpoint,
                'method': method,
                'expected_status': expected_status,
                'actual_status': 'ERROR',
                'success': False,
                'error': str(e)
            }
            self.test_results.append(result)
            return False, {}

    def test_verified_user_login(self):
        """Test login with verified user amits.joys@gmail.com"""
        login_data = {
            "email": "amits.joys@gmail.com",
            "password": "ij@123"
        }
        
        success, response = self.run_test(
            "Verified User Login",
            "POST",
            "auth/login",
            200,
            data=login_data
        )
        
        if success and response:
            self.token = response.get('access_token')
            user_info = response.get('user', {})
            
            if self.token:
                self.log(f"✅ Verified user login successful - Token received")
                self.log(f"   User ID: {user_info.get('id', 'N/A')}")
                self.log(f"   User Email: {user_info.get('email', 'N/A')}")
                return True
            else:
                self.log("❌ No access token in response")
                return False
        
        return success

    def test_new_user_registration(self):
        """Test registration with a new email - should return requires_verification"""
        test_email = f"test_{int(time.time())}@example.com"
        register_data = {
            "email": test_email,
            "password": "TestPassword123!",
            "full_name": "Test User"
        }
        
        success, response = self.run_test(
            "New User Registration",
            "POST",
            "auth/register",
            200,
            data=register_data
        )
        
        if success and response:
            requires_verification = response.get('requires_verification')
            access_token = response.get('access_token')
            message = response.get('message', '')
            
            if requires_verification and not access_token:
                self.log(f"✅ Registration returns requires_verification=True and NO access_token")
                self.log(f"   Message: {message}")
                self.log(f"   Email: {response.get('email')}")
                return True
            else:
                self.log(f"❌ Expected requires_verification=True and no access_token")
                self.log(f"   requires_verification: {requires_verification}")
                self.log(f"   access_token present: {bool(access_token)}")
                return False
        
        return success

    def test_invalid_otp_verification(self):
        """Test OTP verification with invalid OTP"""
        otp_data = {
            "email": "nonexistent@example.com",
            "otp": "123456"
        }
        
        success, response = self.run_test(
            "Invalid OTP Verification",
            "POST",
            "auth/verify-otp",
            400,
            data=otp_data
        )
        
        if success:
            self.log(f"✅ Invalid OTP correctly returns 400 error")
            return True
        
        return success

    def test_resend_otp_nonexistent_email(self):
        """Test resend OTP with non-existent email"""
        resend_data = {
            "email": "nonexistent@example.com"
        }
        
        success, response = self.run_test(
            "Resend OTP Non-existent Email",
            "POST",
            "auth/resend-otp",
            404,
            data=resend_data
        )
        
        if success:
            self.log(f"✅ Resend OTP with non-existent email correctly returns 404")
            return True
        
        return success

    def test_existing_endpoints_with_auth(self):
        """Test all existing endpoints work after login"""
        endpoints_to_test = [
            ("GET /api/intents", "intents", 8),
            ("GET /api/knowledge-base", "knowledge-base", 8),
            ("GET /api/leads", "leads", 3),
            ("GET /api/campaign/templates", "campaign/templates", 3),
            ("GET /api/campaign/contacts", "campaign/contacts", 8),
            ("GET /api/campaign/campaigns", "campaign/campaigns", 1),
            ("GET /api/health", "health", None)
        ]
        
        all_passed = True
        
        for endpoint_name, endpoint_path, expected_count in endpoints_to_test:
            success, response = self.run_test(
                f"Existing Endpoint {endpoint_name}",
                "GET",
                endpoint_path,
                200,
                auth_required=True
            )
            
            if success:
                if endpoint_path == "health":
                    status = response.get('status')
                    if status == 'healthy':
                        self.log(f"   Health status: {status}")
                    else:
                        all_passed = False
                        self.log(f"❌ Health endpoint not healthy: {status}")
                elif expected_count is not None and isinstance(response, list):
                    actual_count = len(response)
                    if actual_count == expected_count:
                        self.log(f"   Found {actual_count} items (expected {expected_count}) ✅")
                    else:
                        all_passed = False
                        self.log(f"❌ Expected {expected_count} items, got {actual_count}")
                else:
                    self.log(f"   Response received ✅")
            else:
                all_passed = False
        
        return all_passed

    def print_final_results(self):
        """Print final test results summary"""
        self.log("=" * 60)
        self.log("OTP BACKEND API TEST RESULTS SUMMARY")
        self.log("=" * 60)
        
        self.log(f"Total tests run: {self.tests_run}")
        self.log(f"Tests passed: {self.tests_passed}")
        self.log(f"Success rate: {(self.tests_passed/self.tests_run*100):.1f}%")
        
        self.log("\nDetailed Results:")
        for result in self.test_results:
            status = "✅" if result['success'] else "❌"
            self.log(f"{status} {result['test_name']} - {result['actual_status']}")
        
        return self.tests_passed == self.tests_run

def main():
    """Main test execution"""
    print("AI Email Assistant OTP Backend API Test")
    print("=" * 50)
    
    tester = OTPBackendTester()
    
    # Run tests in order
    tests = [
        tester.test_verified_user_login,
        tester.test_existing_endpoints_with_auth,
        tester.test_new_user_registration,
        tester.test_invalid_otp_verification,
        tester.test_resend_otp_nonexistent_email
    ]
    
    all_passed = True
    for test_func in tests:
        try:
            result = test_func()
            if not result:
                all_passed = False
        except Exception as e:
            tester.log(f"❌ Test {test_func.__name__} failed with exception: {str(e)}")
            all_passed = False
        
        print()  # Add spacing between tests
    
    # Print final results
    final_success = tester.print_final_results()
    
    return 0 if final_success else 1

if __name__ == "__main__":
    sys.exit(main())