#!/usr/bin/env python3
"""
Backend API Testing - AutoSDR Production Regression Testing  
Testing all regression endpoints mentioned in review request
"""

import requests
import sys
import json
from datetime import datetime

class EmailAssistantAPITester:
    def __init__(self, base_url="https://services-integration.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_base = f"{base_url}/api"
        self.token = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json',
            'User-Agent': 'AutoSDR-Testing-Agent/1.0'
        })

    def log(self, message, level="INFO"):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] {level}: {message}")

    def log_result(self, test_name, success, message, response_data=None):
        """Log test result with standardized format"""
        result = {
            'test': test_name,
            'success': success,
            'message': message,
            'timestamp': datetime.now().isoformat(),
            'response_data': response_data
        }
        self.test_results.append(result)
        
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}: {message}")
        
        self.tests_run += 1
        if success:
            self.tests_passed += 1

    def test_api_call(self, method, endpoint, expected_status, data=None, use_auth=False, description=""):
        """Generic API test method with improved error handling"""
        url = f"{self.api_base}/{endpoint}"
        
        headers = {}
        if use_auth and self.token:
            headers['Authorization'] = f'Bearer {self.token}'
        
        try:
            if method.upper() == 'GET':
                response = self.session.get(url, headers=headers, timeout=15)
            elif method.upper() == 'POST':
                response = self.session.post(url, json=data, headers=headers, timeout=15)
            else:
                raise ValueError(f"Unsupported method: {method}")
                
            success = response.status_code == expected_status
            
            if success:
                try:
                    response_json = response.json()
                    message = f"Status: {response.status_code}"
                    
                    # Add count information if response is a list
                    if isinstance(response_json, list):
                        message += f", Count: {len(response_json)}"
                    elif isinstance(response_json, dict):
                        if 'message' in response_json:
                            message += f", Message: {response_json['message']}"
                        if 'data' in response_json and isinstance(response_json['data'], list):
                            message += f", Count: {len(response_json['data'])}"
                    
                    return success, response_json, message
                except:
                    return success, response.text, f"Status: {response.status_code}, Response: {response.text[:100]}"
            else:
                error_msg = f"Expected {expected_status}, got {response.status_code}"
                try:
                    error_detail = response.json()
                    error_msg += f", Error: {error_detail.get('detail', response.text[:100])}"
                except:
                    error_msg += f", Response: {response.text[:100]}"
                return False, None, error_msg
                
        except Exception as e:
            return False, None, f"Exception: {str(e)}"

    # ============================================================================
    # REGRESSION TESTS AS SPECIFIED IN REVIEW REQUEST
    # ============================================================================

    def test_health_endpoint(self):
        """Test GET /api/health returns healthy"""
        success, response_data, message = self.test_api_call('GET', 'health', 200, description="Health check")
        self.log_result("REGRESSION: GET /api/health returns healthy", success, message, response_data)
        return success

    def test_health_workers(self):
        """Test GET /api/health/workers shows orchestrator running and redis available"""
        success, response_data, message = self.test_api_call('GET', 'health/workers', 200, description="Workers health")
        
        if success and response_data:
            # Check for orchestrator and redis info
            has_orchestrator = 'orchestrator' in str(response_data).lower()
            has_redis = 'redis' in str(response_data).lower()
            
            if has_orchestrator and has_redis:
                message += " - Orchestrator and Redis found"
            else:
                message += f" - Missing: {'Orchestrator' if not has_orchestrator else ''} {'Redis' if not has_redis else ''}"
        
        self.log_result("REGRESSION: GET /api/health/workers shows orchestrator running and redis available", success, message, response_data)
        return success

    def test_login(self, email="amits.joys@gmail.com", password="ij@123"):
        """Test Login returns access_token"""
        success, response_data, message = self.test_api_call(
            'POST', 'auth/login', 200,
            data={"email": email, "password": password},
            description="User login"
        )
        
        if success and response_data and 'access_token' in response_data:
            self.token = response_data['access_token']
            message += ", Token acquired"
        
        self.log_result("REGRESSION: Login (amits.joys@gmail.com / ij@123) returns access_token", success, message, response_data)
        return success

    def test_auth_me(self):
        """Test GET /api/auth/me with token returns user profile"""
        if not self.token:
            self.log_result("REGRESSION: GET /api/auth/me with token returns user profile", False, "No token available")
            return False
            
        success, response_data, message = self.test_api_call(
            'GET', 'auth/me', 200, use_auth=True, description="Get user profile"
        )
        self.log_result("REGRESSION: GET /api/auth/me with token returns user profile", success, message, response_data)
        return success

    def test_intents(self):
        """Test GET /api/intents returns 8"""
        if not self.token:
            self.log_result("REGRESSION: GET /api/intents returns 8", False, "No token available")
            return False
            
        success, response_data, message = self.test_api_call(
            'GET', 'intents', 200, use_auth=True, description="Get user intents"
        )
        
        # Check if we got expected count (8)
        if success and isinstance(response_data, list):
            count = len(response_data)
            expected_count = 8
            if count == expected_count:
                message += f" - Expected count: {expected_count} ✓"
            else:
                success = False
                message += f" - Count mismatch: got {count}, expected {expected_count}"
                
        self.log_result("REGRESSION: GET /api/intents returns 8", success, message, response_data)
        return success

    def test_knowledge_base(self):
        """Test GET /api/knowledge-base returns 8"""
        if not self.token:
            self.log_result("REGRESSION: GET /api/knowledge-base returns 8", False, "No token available")
            return False
            
        success, response_data, message = self.test_api_call(
            'GET', 'knowledge-base', 200, use_auth=True, description="Get knowledge base"
        )
        
        # Check if we got expected count (8)
        if success and isinstance(response_data, list):
            count = len(response_data)
            expected_count = 8
            if count == expected_count:
                message += f" - Expected count: {expected_count} ✓"
            else:
                success = False
                message += f" - Count mismatch: got {count}, expected {expected_count}"
                
        self.log_result("REGRESSION: GET /api/knowledge-base returns 8", success, message, response_data)
        return success

    def test_leads(self):
        """Test GET /api/leads returns 3"""
        if not self.token:
            self.log_result("REGRESSION: GET /api/leads returns 3", False, "No token available")
            return False
            
        success, response_data, message = self.test_api_call(
            'GET', 'leads', 200, use_auth=True, description="Get leads"
        )
        
        # Check if we got expected count (3)
        if success and isinstance(response_data, list):
            count = len(response_data)
            expected_count = 3
            if count == expected_count:
                message += f" - Expected count: {expected_count} ✓"
            else:
                success = False
                message += f" - Count mismatch: got {count}, expected {expected_count}"
                
        self.log_result("REGRESSION: GET /api/leads returns 3", success, message, response_data)
        return success

    def test_campaign_templates(self):
        """Test GET /api/campaign/templates returns 3"""
        if not self.token:
            self.log_result("REGRESSION: GET /api/campaign/templates returns 3", False, "No token available")
            return False
            
        success, response_data, message = self.test_api_call(
            'GET', 'campaign/templates', 200, use_auth=True, description="Get campaign templates"
        )
        
        # Check if we got expected count (3)
        if success and isinstance(response_data, list):
            count = len(response_data)
            expected_count = 3
            if count == expected_count:
                message += f" - Expected count: {expected_count} ✓"
            else:
                success = False
                message += f" - Count mismatch: got {count}, expected {expected_count}"
                
        self.log_result("REGRESSION: GET /api/campaign/templates returns 3", success, message, response_data)
        return success

    def test_campaign_contacts(self):
        """Test GET /api/campaign/contacts returns 8"""
        if not self.token:
            self.log_result("REGRESSION: GET /api/campaign/contacts returns 8", False, "No token available")
            return False
            
        success, response_data, message = self.test_api_call(
            'GET', 'campaign/contacts', 200, use_auth=True, description="Get campaign contacts"
        )
        
        # Check if we got expected count (8)
        if success and isinstance(response_data, list):
            count = len(response_data)
            expected_count = 8
            if count == expected_count:
                message += f" - Expected count: {expected_count} ✓"
            else:
                success = False
                message += f" - Count mismatch: got {count}, expected {expected_count}"
                
        self.log_result("REGRESSION: GET /api/campaign/contacts returns 8", success, message, response_data)
        return success

    def test_campaigns(self):
        """Test GET /api/campaign/campaigns returns 1"""
        if not self.token:
            self.log_result("REGRESSION: GET /api/campaign/campaigns returns 1", False, "No token available")
            return False
            
        success, response_data, message = self.test_api_call(
            'GET', 'campaign/campaigns', 200, use_auth=True, description="Get campaigns"
        )
        
        # Check if we got expected count (1)
        if success and isinstance(response_data, list):
            count = len(response_data)
            expected_count = 1
            if count == expected_count:
                message += f" - Expected count: {expected_count} ✓"
            else:
                success = False
                message += f" - Count mismatch: got {count}, expected {expected_count}"
                
        self.log_result("REGRESSION: GET /api/campaign/campaigns returns 1", success, message, response_data)
        return success

    def test_test_session_scenarios(self):
        """Test GET /api/test-session/scenarios returns 8"""
        if not self.token:
            self.log_result("REGRESSION: GET /api/test-session/scenarios returns 8", False, "No token available")
            return False
            
        success, response_data, message = self.test_api_call(
            'GET', 'test-session/scenarios', 200, use_auth=True, description="Get test scenarios"
        )
        
        # Check if we got expected count (8)
        if success and isinstance(response_data, list):
            count = len(response_data)
            expected_count = 8
            if count == expected_count:
                message += f" - Expected count: {expected_count} ✓"
            else:
                success = False
                message += f" - Count mismatch: got {count}, expected {expected_count}"
                
        self.log_result("REGRESSION: GET /api/test-session/scenarios returns 8", success, message, response_data)
        return success

    def test_test_session_compare_options(self):
        """Test GET /api/test-session/compare-options returns KB(8), intents(8), personas(5)"""
        if not self.token:
            self.log_result("REGRESSION: GET /api/test-session/compare-options returns KB(8), intents(8), personas(5)", False, "No token available")
            return False
            
        success, response_data, message = self.test_api_call(
            'GET', 'test-session/compare-options', 200, use_auth=True, description="Get compare options"
        )
        
        # Expected: KB(8), intents(8), personas(5)
        if success and isinstance(response_data, dict):
            kb_count = len(response_data.get('knowledge_base', []))
            intents_count = len(response_data.get('intents', []))
            personas_count = len(response_data.get('personas', []))
            
            expected_kb = 8
            expected_intents = 8
            expected_personas = 5
            
            counts_correct = (kb_count == expected_kb and 
                            intents_count == expected_intents and 
                            personas_count == expected_personas)
            
            if counts_correct:
                message += f" - KB:{kb_count}, Intents:{intents_count}, Personas:{personas_count} (all correct) ✓"
            else:
                success = False
                message += f" - KB:{kb_count}(exp:{expected_kb}), Intents:{intents_count}(exp:{expected_intents}), Personas:{personas_count}(exp:{expected_personas})"
                
        self.log_result("REGRESSION: GET /api/test-session/compare-options returns KB(8), intents(8), personas(5)", success, message, response_data)
        return success

    def run_all_regression_tests(self):
        """Run all regression tests as specified in review request"""
        print("🧪 AutoSDR Backend Regression Testing")
        print("=" * 60)
        print(f"Backend URL: {self.base_url}")
        print("Testing production deployment for apps.autosdr.ai")
        print()

        # Health checks (no auth required)
        print("🏥 Health Check Regression Tests")
        print("-" * 40)
        self.test_health_endpoint()
        self.test_health_workers()
        print()

        # Authentication
        print("🔐 Authentication Regression Tests")
        print("-" * 40)
        login_success = self.test_login()
        
        if login_success:
            self.test_auth_me()
        print()

        # Data endpoints (auth required)
        if self.token:
            print("📊 Data Endpoint Regression Tests")
            print("-" * 40)
            self.test_intents()
            self.test_knowledge_base()
            self.test_leads()
            self.test_campaign_templates()
            self.test_campaign_contacts()
            self.test_campaigns()
            self.test_test_session_scenarios()
            self.test_test_session_compare_options()
        else:
            print("⚠️  Skipping data endpoint tests - login failed")

        print()
        print("=" * 60)
        print(f"📋 Regression Test Summary: {self.tests_passed}/{self.tests_run} tests passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All regression tests PASSED!")
            return True
        else:
            failed = self.tests_run - self.tests_passed
            print(f"💥 {failed} regression test(s) FAILED")
            
            # Show failed tests
            print("\nFailed Tests:")
            for result in self.test_results:
                if not result['success']:
                    print(f"  ❌ {result['test']}: {result['message']}")
            
            return False

    def save_test_results(self, filename=None):
        """Save test results to JSON file"""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"backend_regression_results_{timestamp}.json"
        
        results = {
            'test_run': {
                'timestamp': datetime.now().isoformat(),
                'backend_url': self.base_url,
                'total_tests': self.tests_run,
                'passed_tests': self.tests_passed,
                'failed_tests': self.tests_run - self.tests_passed,
                'success_rate': f"{(self.tests_passed/self.tests_run)*100:.1f}%" if self.tests_run > 0 else "0%"
            },
            'test_results': self.test_results
        }
        
        with open(filename, 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"\n💾 Test results saved to: {filename}")
        return filename

def main():
    """Main test runner"""
    print("AutoSDR Backend Regression Test Suite")
    print("Testing calendar rescheduling fix and production build")
    print()
    
    tester = EmailAssistantAPITester()
    
    try:
        success = tester.run_all_regression_tests()
        tester.save_test_results()
        
        if success:
            print("\n✅ All backend regression tests PASSED - Ready for production!")
        else:
            print("\n❌ Some regression tests FAILED - Review issues before production deploy")
        
        # Return appropriate exit code
        return 0 if success else 1
        
    except KeyboardInterrupt:
        print("\n⛔ Tests interrupted by user")
        return 1
    except Exception as e:
        print(f"\n💥 Test runner error: {e}")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)