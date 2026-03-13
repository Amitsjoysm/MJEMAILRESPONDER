#!/usr/bin/env python3
"""
Backend API Testing for AI Email Assistant
Testing specific endpoints mentioned in review request
"""

import requests
import sys
from datetime import datetime

class EmailAssistantAPITester:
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
                response = requests.get(url, headers=headers, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=10)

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

    def test_health(self):
        """Test basic health endpoint"""
        success, response = self.run_test(
            "Backend Health Check",
            "GET",
            "health",
            200
        )
        
        if success and response:
            status = response.get('status')
            database = response.get('database')
            self.log(f"   Status: {status}")
            self.log(f"   Database: {database}")
            
            if status == 'healthy' and database == 'connected':
                self.log("✅ Backend is healthy and database is connected")
                return True
            else:
                self.log("❌ Backend or database not healthy")
                return False
        return success

    def test_worker_health(self):
        """Test worker health endpoint"""
        success, response = self.run_test(
            "Worker Health Check",
            "GET", 
            "health/workers",
            200
        )
        
        if success and response:
            # Check if orchestrator is mentioned in response
            orchestrator_info = response.get('orchestrator', {})
            if orchestrator_info:
                self.log(f"   Orchestrator running: {orchestrator_info.get('running', False)}")
                self.log(f"   Active tasks: {orchestrator_info.get('active_tasks', 0)}")
            
            # Check AI concurrency info
            ai_concurrency = response.get('ai_concurrency', {})
            if ai_concurrency:
                self.log(f"   AI concurrency available: True")
            
            return True
        
        return success

    def test_login(self):
        """Test login with seeded user credentials"""
        login_data = {
            "email": "amits.joys@gmail.com",
            "password": "ij@123"
        }
        
        success, response = self.run_test(
            "User Login",
            "POST",
            "auth/login",
            200,
            data=login_data
        )
        
        if success and response:
            self.token = response.get('access_token')
            user_info = response.get('user', {})
            
            if self.token:
                self.log(f"✅ Login successful - Token received")
                self.log(f"   User ID: {user_info.get('id', 'N/A')}")
                self.log(f"   User Email: {user_info.get('email', 'N/A')}")
                return True
            else:
                self.log("❌ No access token in response")
                return False
        
        return success

    def test_intents(self):
        """Test intents endpoint - should return 8 intents"""
        success, response = self.run_test(
            "Intents Retrieval", 
            "GET",
            "intents",
            200,
            auth_required=True
        )
        
        if success and isinstance(response, list):
            intent_count = len(response)
            self.log(f"   Found {intent_count} intents")
            
            if intent_count == 8:
                self.log("✅ Correct number of intents (8)")
                # Log a few intent names
                for i, intent in enumerate(response[:3]):
                    self.log(f"   Intent {i+1}: {intent.get('name', 'Unknown')}")
                return True
            else:
                self.log(f"❌ Expected 8 intents, got {intent_count}")
                return False
        
        return success

    def test_knowledge_base(self):
        """Test knowledge base endpoint - should return 8 entries"""
        success, response = self.run_test(
            "Knowledge Base Retrieval",
            "GET", 
            "knowledge-base",
            200,
            auth_required=True
        )
        
        if success and isinstance(response, list):
            kb_count = len(response)
            self.log(f"   Found {kb_count} knowledge base entries")
            
            if kb_count == 8:
                self.log("✅ Correct number of knowledge base entries (8)")
                # Log a few entry titles
                for i, entry in enumerate(response[:3]):
                    self.log(f"   Entry {i+1}: {entry.get('title', 'Unknown')}")
                return True
            else:
                self.log(f"❌ Expected 8 knowledge base entries, got {kb_count}")
                return False
        
        return success

    def test_campaign_templates(self):
        """Test campaign templates endpoint - should return 3 templates"""
        success, response = self.run_test(
            "Campaign Templates",
            "GET",
            "campaign/templates", 
            200,
            auth_required=True
        )
        
        if success and isinstance(response, list):
            template_count = len(response)
            self.log(f"   Found {template_count} campaign templates")
            
            if template_count == 3:
                self.log("✅ Correct number of campaign templates (3)")
                # Log template names
                for i, template in enumerate(response):
                    self.log(f"   Template {i+1}: {template.get('name', 'Unknown')}")
                return True
            else:
                self.log(f"❌ Expected 3 campaign templates, got {template_count}")
                return False
        
        return success

    def test_campaign_contacts(self):
        """Test campaign contacts endpoint - should return 8 contacts"""
        success, response = self.run_test(
            "Campaign Contacts",
            "GET",
            "campaign/contacts",
            200,
            auth_required=True
        )
        
        if success and isinstance(response, list):
            contact_count = len(response)
            self.log(f"   Found {contact_count} campaign contacts")
            
            if contact_count == 8:
                self.log("✅ Correct number of campaign contacts (8)")
                # Log a few contact emails
                for i, contact in enumerate(response[:3]):
                    self.log(f"   Contact {i+1}: {contact.get('email', 'Unknown')}")
                return True
            else:
                self.log(f"❌ Expected 8 campaign contacts, got {contact_count}")
                return False
        
        return success

    def test_campaigns(self):
        """Test campaigns endpoint - should return 1 campaign"""
        success, response = self.run_test(
            "Campaigns",
            "GET",
            "campaign/campaigns",
            200,
            auth_required=True
        )
        
        if success and isinstance(response, list):
            campaign_count = len(response)
            self.log(f"   Found {campaign_count} campaigns")
            
            if campaign_count == 1:
                self.log("✅ Correct number of campaigns (1)")
                # Log campaign details
                if response:
                    campaign = response[0]
                    self.log(f"   Campaign: {campaign.get('name', 'Unknown')}")
                    self.log(f"   Status: {campaign.get('status', 'Unknown')}")
                return True
            else:
                self.log(f"❌ Expected 1 campaign, got {campaign_count}")
                return False
        
        return success

    def test_leads(self):
        """Test leads endpoint - should return 3 leads"""
        success, response = self.run_test(
            "Leads",
            "GET",
            "leads",
            200,
            auth_required=True
        )
        
        if success and isinstance(response, list):
            lead_count = len(response)
            self.log(f"   Found {lead_count} leads")
            
            if lead_count == 3:
                self.log("✅ Correct number of leads (3)")
                # Log lead details
                for i, lead in enumerate(response):
                    self.log(f"   Lead {i+1}: {lead.get('email', 'Unknown')} - {lead.get('status', 'Unknown')}")
                return True
            else:
                self.log(f"❌ Expected 3 leads, got {lead_count}")
                return False
        
        return success

    def test_test_session_scenarios(self):
        """Test GET /api/test-session/scenarios - should return 8 preset scenarios with auth"""
        success, response = self.run_test(
            "Test Session Scenarios",
            "GET",
            "test-session/scenarios", 
            200,
            auth_required=True
        )
        
        if success and isinstance(response, list):
            scenario_count = len(response)
            self.log(f"   Found {scenario_count} scenarios")
            
            if scenario_count == 8:
                self.log("✅ Correct number of test scenarios (8)")
                # Log scenario details
                for i, scenario in enumerate(response[:3]):
                    self.log(f"   Scenario {i+1}: {scenario.get('title', 'Unknown')} ({scenario.get('category', 'Unknown')})")
                
                # Check required fields
                first_scenario = response[0] if response else {}
                required_fields = ['id', 'title', 'description', 'icon', 'category', 'from_email', 'subject', 'body']
                missing_fields = [field for field in required_fields if field not in first_scenario]
                
                if not missing_fields:
                    self.log("✅ All required scenario fields present")
                    return True
                else:
                    self.log(f"❌ Missing scenario fields: {missing_fields}")
                    return False
            else:
                self.log(f"❌ Expected 8 scenarios, got {scenario_count}")
                return False
        
        return success

    def test_test_session_send_message(self):
        """Test POST /api/test-session/send-message - processes an email and returns comprehensive response"""
        # Use first scenario data for testing
        test_message = {
            "from_email": "sarah.chen@techstartup.io", 
            "subject": "Pricing for a growing startup",
            "body": "Hi there,\n\nWe're a tech startup with about 50 employees and growing fast. Our team spends too much time managing emails manually.\n\nCould you share your pricing plans? We're particularly interested in automation features and CRM integration.\n\nThanks,\nSarah Chen\nCOO, TechStartup.io",
            "is_reply": False
        }
        
        success, response = self.run_test(
            "Test Session Send Message",
            "POST", 
            "test-session/send-message",
            200,
            data=test_message,
            auth_required=True
        )
        
        if success and isinstance(response, dict):
            # Check required response fields
            required_fields = [
                'session_id', 'conversation_history', 'processing_pipeline', 
                'reply_suggestions', 'lead_info', 'follow_ups', 'agent_actions',
                'calendar_events', 'summary'
            ]
            missing_fields = [field for field in required_fields if field not in response]
            
            if not missing_fields:
                self.log("✅ All required response fields present")
                self.log(f"   Session ID: {response.get('session_id', 'N/A')}")
                self.log(f"   Conversation messages: {len(response.get('conversation_history', []))}")
                self.log(f"   Pipeline steps: {len(response.get('processing_pipeline', []))}")
                self.log(f"   Reply suggestions: {len(response.get('reply_suggestions', []))}")
                self.log(f"   Agent actions: {len(response.get('agent_actions', []))}")
                
                # Store session_id for follow-up test
                self.test_session_id = response.get('session_id')
                return True
            else:
                self.log(f"❌ Missing response fields: {missing_fields}")
                return False
        
        return success

    def test_test_session_reply_cancels_followups(self):
        """Test POST /api/test-session/send-message with is_reply=true cancels previous follow-ups"""
        if not hasattr(self, 'test_session_id') or not self.test_session_id:
            self.log("❌ No test session ID available, skipping reply test")
            return False
            
        reply_message = {
            "session_id": self.test_session_id,
            "from_email": "sarah.chen@techstartup.io",
            "subject": "Re: Pricing for a growing startup", 
            "body": "Thanks for the information! That sounds perfect. Can we schedule a demo call next week?",
            "is_reply": True
        }
        
        success, response = self.run_test(
            "Test Session Reply Cancels Follow-ups",
            "POST",
            "test-session/send-message",
            200, 
            data=reply_message,
            auth_required=True
        )
        
        if success and isinstance(response, dict):
            # Check if follow-ups were cancelled
            agent_actions = response.get('agent_actions', [])
            followup_cancelled_action = next(
                (action for action in agent_actions if action.get('action') == 'followups_cancelled'),
                None
            )
            
            if followup_cancelled_action:
                self.log("✅ Follow-ups were cancelled on reply")
                cancelled_count = followup_cancelled_action.get('details', {}).get('count', 0)
                self.log(f"   Cancelled follow-ups: {cancelled_count}")
                return True
            else:
                self.log("❌ No follow-up cancellation action found")
                return False
        
        return success

    def print_final_results(self):
        """Print final test results summary"""
        self.log("=" * 60)
        self.log("BACKEND API TEST RESULTS SUMMARY")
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
    print("AI Email Assistant Backend API Test")
    print("=" * 50)
    
    tester = EmailAssistantAPITester()
    
    # Run all tests in order
    tests = [
        tester.test_health,
        tester.test_worker_health,
        tester.test_login,
        tester.test_intents,
        tester.test_knowledge_base,
        tester.test_campaign_templates,
        tester.test_campaign_contacts,
        tester.test_campaigns,
        tester.test_leads,
        tester.test_test_session_scenarios,
        tester.test_test_session_send_message,
        tester.test_test_session_reply_cancels_followups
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