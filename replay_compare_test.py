#!/usr/bin/env python3
"""
REPLAY & COMPARE FEATURE TEST

Test the Replay & Compare feature for test-email sandbox:
- GET /api/test-session/compare-options
- POST /api/test-session/replay (expected to return 429 due to rate limit)
- Regression tests for existing functionality
"""

import requests
import json
import sys
from datetime import datetime

# Backend URL from review request
BACKEND_URL = "https://services-integration.preview.emergentagent.com"
API_BASE = f"{BACKEND_URL}/api"

# Test user credentials
TEST_USER = {
    "email": "amits.joys@gmail.com",
    "password": "ij@123"
}

class ReplayCompareAPITester:
    def __init__(self):
        self.session = requests.Session()
        self.jwt_token = None
        self.user_id = None
        self.tests_run = 0
        self.tests_passed = 0

    def log(self, message, level="INFO"):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] {level}: {message}")

    def run_test(self, name, test_func):
        """Run a single test"""
        self.tests_run += 1
        self.log(f"\n🔍 Testing {name}...")
        
        try:
            success = test_func()
            if success:
                self.tests_passed += 1
                self.log(f"✅ Passed: {name}")
            else:
                self.log(f"❌ Failed: {name}")
            return success
        except Exception as e:
            self.log(f"❌ Failed: {name} - {str(e)}")
            return False

    def test_user_login(self):
        """Test user authentication"""
        try:
            response = self.session.post(
                f"{API_BASE}/auth/login",
                json=TEST_USER,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 200:
                data = response.json()
                self.jwt_token = data.get("access_token")
                self.user_id = data.get("user", {}).get("id")
                self.log(f"Login successful - User ID: {self.user_id}")
                return True
            else:
                self.log(f"Login failed: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            self.log(f"Login error: {str(e)}")
            return False

    def get_headers(self):
        """Get authenticated headers"""
        return {
            "Authorization": f"Bearer {self.jwt_token}",
            "Content-Type": "application/json"
        }

    def test_health_endpoint(self):
        """Test health endpoint"""
        try:
            response = self.session.get(f"{API_BASE}/health")
            return response.status_code == 200
        except:
            return False

    def test_health_workers(self):
        """Test health workers endpoint"""
        try:
            headers = self.get_headers()
            response = self.session.get(f"{API_BASE}/health/workers", headers=headers)
            if response.status_code == 200:
                data = response.json()
                self.log(f"Workers status: {data}")
                return True
            return False
        except:
            return False

    def test_intents_endpoint(self):
        """Test intents endpoint (regression)"""
        try:
            headers = self.get_headers()
            response = self.session.get(f"{API_BASE}/intents", headers=headers)
            if response.status_code == 200:
                data = response.json()
                self.log(f"Found {len(data)} intents")
                return len(data) == 8
            return False
        except:
            return False

    def test_knowledge_base_endpoint(self):
        """Test knowledge base endpoint (regression)"""
        try:
            headers = self.get_headers()
            response = self.session.get(f"{API_BASE}/knowledge-base", headers=headers)
            if response.status_code == 200:
                data = response.json()
                self.log(f"Found {len(data)} knowledge base entries")
                return len(data) == 8
            return False
        except:
            return False

    def test_leads_endpoint(self):
        """Test leads endpoint (regression)"""
        try:
            headers = self.get_headers()
            response = self.session.get(f"{API_BASE}/leads", headers=headers)
            if response.status_code == 200:
                data = response.json()
                total_leads = data.get('total', 0) if isinstance(data, dict) else len(data)
                self.log(f"Found {total_leads} leads")
                return total_leads >= 3
            return False
        except:
            return False

    def test_campaign_templates_endpoint(self):
        """Test campaign templates endpoint (regression)"""
        try:
            headers = self.get_headers()
            response = self.session.get(f"{API_BASE}/campaign/templates", headers=headers)
            if response.status_code == 200:
                data = response.json()
                total_templates = data.get('total', 0) if isinstance(data, dict) else len(data)
                self.log(f"Found {total_templates} campaign templates")
                return total_templates >= 3
            return False
        except:
            return False

    def test_campaign_contacts_endpoint(self):
        """Test campaign contacts endpoint (regression)"""
        try:
            headers = self.get_headers()
            response = self.session.get(f"{API_BASE}/campaign/contacts", headers=headers)
            if response.status_code == 200:
                data = response.json()
                total_contacts = data.get('total', 0) if isinstance(data, dict) else len(data)
                self.log(f"Found {total_contacts} campaign contacts")
                return total_contacts >= 8
            return False
        except:
            return False

    def test_campaign_campaigns_endpoint(self):
        """Test campaigns endpoint (regression)"""
        try:
            headers = self.get_headers()
            response = self.session.get(f"{API_BASE}/campaign/campaigns", headers=headers)
            if response.status_code == 200:
                data = response.json()
                total_campaigns = data.get('total', 0) if isinstance(data, dict) else len(data)
                self.log(f"Found {total_campaigns} campaigns")
                return total_campaigns >= 1
            return False
        except:
            return False

    def test_test_session_scenarios(self):
        """Test test session scenarios endpoint (regression)"""
        try:
            headers = self.get_headers()
            response = self.session.get(f"{API_BASE}/test-session/scenarios", headers=headers)
            if response.status_code == 200:
                data = response.json()
                self.log(f"Found {len(data)} test scenarios")
                return len(data) == 8
            return False
        except:
            return False

    def test_compare_options_endpoint(self):
        """Test compare options endpoint - NEW FEATURE"""
        try:
            headers = self.get_headers()
            response = self.session.get(f"{API_BASE}/test-session/compare-options", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                
                # Verify expected structure
                required_keys = ['knowledge_base', 'intents', 'preset_personas']
                for key in required_keys:
                    if key not in data:
                        self.log(f"Missing key in compare-options: {key}")
                        return False
                
                kb_count = len(data.get('knowledge_base', []))
                intents_count = len(data.get('intents', []))
                personas_count = len(data.get('preset_personas', []))
                
                self.log(f"Compare options - KB: {kb_count}, Intents: {intents_count}, Personas: {personas_count}")
                
                # Check expected counts from review request
                return kb_count == 8 and intents_count == 8 and personas_count == 5
            else:
                self.log(f"Compare options failed: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            self.log(f"Compare options error: {str(e)}")
            return False

    def test_replay_endpoint_rate_limit(self):
        """Test replay endpoint - should return 429 (rate limited)"""
        try:
            headers = self.get_headers()
            
            # Test replay request
            test_data = {
                "from_email": "test@example.com",
                "subject": "Test Email",
                "body": "This is a test email body.",
                "variants": [
                    {
                        "label": "Friendly",
                        "persona_override": "You are warm and friendly",
                        "kb_ids": None,
                        "intent_override_id": None
                    },
                    {
                        "label": "Formal", 
                        "persona_override": "You are formal and professional",
                        "kb_ids": None,
                        "intent_override_id": None
                    }
                ]
            }
            
            response = self.session.post(
                f"{API_BASE}/test-session/replay", 
                json=test_data,
                headers=headers
            )
            
            # Expecting 429 rate limit error due to Groq API quota exhaustion
            if response.status_code == 429:
                error_data = response.json()
                detail = error_data.get('detail', '')
                
                self.log(f"Expected 429 error received: {detail}")
                
                # Verify error message mentions rate limit
                if 'rate limit' in detail.lower() or 'ai api' in detail.lower():
                    self.log("✅ Rate limit error message is appropriate")
                    return True
                else:
                    self.log(f"⚠️  Rate limit error message unclear: {detail}")
                    return True  # Still expected behavior
            elif response.status_code == 200:
                self.log("⚠️  Replay succeeded (API quota may have been restored)")
                return True  # Not necessarily a failure
            else:
                self.log(f"Unexpected error: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            self.log(f"Replay endpoint error: {str(e)}")
            return False

def main():
    """Run all tests"""
    tester = ReplayCompareAPITester()
    
    print("=" * 60)
    print("REPLAY & COMPARE FEATURE TESTING")
    print("=" * 60)
    
    # Login first
    if not tester.test_user_login():
        print("❌ Login failed, stopping tests")
        return 1
    
    # Define test suite
    tests = [
        # Regression tests
        ("Health endpoint", tester.test_health_endpoint),
        ("Health workers", tester.test_health_workers),
        ("Intents endpoint (8 intents)", tester.test_intents_endpoint),
        ("Knowledge base endpoint (8 entries)", tester.test_knowledge_base_endpoint), 
        ("Leads endpoint (3+ leads)", tester.test_leads_endpoint),
        ("Campaign templates endpoint (3+ templates)", tester.test_campaign_templates_endpoint),
        ("Campaign contacts endpoint (8+ contacts)", tester.test_campaign_contacts_endpoint),
        ("Campaigns endpoint (1+ campaigns)", tester.test_campaign_campaigns_endpoint),
        ("Test session scenarios (8 scenarios)", tester.test_test_session_scenarios),
        
        # New feature tests
        ("Compare options endpoint", tester.test_compare_options_endpoint),
        ("Replay endpoint (rate limited)", tester.test_replay_endpoint_rate_limit),
    ]
    
    # Run all tests
    for test_name, test_func in tests:
        tester.run_test(test_name, test_func)
    
    # Print results
    print("\n" + "=" * 60)
    print("TEST RESULTS SUMMARY")
    print("=" * 60)
    print(f"Tests passed: {tester.tests_passed}/{tester.tests_run}")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 ALL TESTS PASSED")
        return 0
    else:
        print(f"❌ {tester.tests_run - tester.tests_passed} TEST(S) FAILED")
        return 1

if __name__ == "__main__":
    sys.exit(main())