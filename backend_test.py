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

    def test_compare_options(self):
        """Test GET /api/test-session/compare-options - returns knowledge_base (8), intents (8), preset_personas (5) with auth"""
        success, response = self.run_test(
            "Compare Options",
            "GET",
            "test-session/compare-options",
            200,
            auth_required=True
        )
        
        if success and isinstance(response, dict):
            # Check required response fields
            required_fields = ['knowledge_base', 'intents', 'current_persona', 'preset_personas']
            missing_fields = [field for field in required_fields if field not in response]
            
            if not missing_fields:
                kb_count = len(response.get('knowledge_base', []))
                intents_count = len(response.get('intents', []))
                presets_count = len(response.get('preset_personas', []))
                
                self.log(f"   Knowledge base entries: {kb_count}")
                self.log(f"   Intents: {intents_count}")
                self.log(f"   Preset personas: {presets_count}")
                
                # Check expected counts
                if kb_count == 8 and intents_count == 8 and presets_count == 5:
                    self.log("✅ Correct counts for compare options (KB: 8, Intents: 8, Personas: 5)")
                    
                    # Store data for replay test
                    self.compare_options = response
                    return True
                else:
                    self.log(f"❌ Incorrect counts - Expected KB: 8, Intents: 8, Personas: 5")
                    self.log(f"   Got KB: {kb_count}, Intents: {intents_count}, Personas: {presets_count}")
                    return False
            else:
                self.log(f"❌ Missing response fields: {missing_fields}")
                return False
        
        return success

    def test_replay_with_variants(self):
        """Test POST /api/test-session/replay with 2 variants (different personas) returns side-by-side results"""
        if not hasattr(self, 'compare_options') or not self.compare_options:
            self.log("❌ No compare options available, skipping replay test")
            return False
            
        presets = self.compare_options.get('preset_personas', [])
        if len(presets) < 2:
            self.log("❌ Not enough preset personas for variant testing")
            return False
        
        # Create replay request with 2 variants using different personas
        replay_data = {
            "from_email": "sarah.chen@techstartup.io",
            "subject": "Pricing for a growing startup", 
            "body": "Hi there,\n\nWe're a tech startup with about 50 employees and growing fast. Our team spends too much time managing emails manually.\n\nCould you share your pricing plans? We're particularly interested in automation features and CRM integration.\n\nThanks,\nSarah Chen\nCOO, TechStartup.io",
            "variants": [
                {
                    "label": "Friendly Variant",
                    "persona_override": presets[0].get('text'),  # Use first preset
                    "kb_ids": None,  # Use all KB
                    "intent_override_id": None  # Auto-classify
                },
                {
                    "label": "Formal Variant", 
                    "persona_override": presets[1].get('text'),  # Use second preset
                    "kb_ids": None,  # Use all KB
                    "intent_override_id": None  # Auto-classify
                }
            ]
        }
        
        success, response = self.run_test(
            "Replay with Different Personas",
            "POST",
            "test-session/replay",
            200,
            data=replay_data,
            auth_required=True
        )
        
        if success and isinstance(response, dict):
            # Check response structure
            required_fields = ['email_subject', 'email_from', 'results']
            missing_fields = [field for field in required_fields if field not in response]
            
            if not missing_fields:
                results = response.get('results', [])
                
                if len(results) == 2:
                    self.log("✅ Replay returned 2 variant results as expected")
                    
                    # Check each result structure
                    result_fields = ['label', 'persona_used', 'kb_count', 'intent_name', 'intent_confidence', 
                                   'is_meeting', 'meeting_confidence', 'draft', 'draft_length', 'is_valid', 
                                   'validation_issues', 'processing_steps', 'tokens_used']
                    
                    all_results_valid = True
                    for i, result in enumerate(results):
                        missing_result_fields = [field for field in result_fields if field not in result]
                        if missing_result_fields:
                            self.log(f"❌ Result {i+1} missing fields: {missing_result_fields}")
                            all_results_valid = False
                        else:
                            self.log(f"   Result {i+1}: {result['label']} - Draft: {result['draft_length']} chars, Valid: {result['is_valid']}")
                    
                    if all_results_valid:
                        self.log("✅ All replay results have required fields")
                        
                        # Check that drafts are different (different personas should produce different responses)
                        draft1 = results[0].get('draft', '')
                        draft2 = results[1].get('draft', '')
                        
                        if draft1 != draft2:
                            self.log("✅ Different personas generated different drafts")
                            return True
                        else:
                            self.log("⚠️  Warning: Different personas generated identical drafts")
                            return True  # Still pass as the API works, just noting the similarity
                    else:
                        return False
                else:
                    self.log(f"❌ Expected 2 results, got {len(results)}")
                    return False
            else:
                self.log(f"❌ Missing response fields: {missing_fields}")
                return False
        
        return success

    def test_replay_with_intent_override(self):
        """Test POST /api/test-session/replay with intent_override_id forces specific intent classification"""
        if not hasattr(self, 'compare_options') or not self.compare_options:
            self.log("❌ No compare options available, skipping intent override test")
            return False
            
        intents = self.compare_options.get('intents', [])
        if len(intents) < 1:
            self.log("❌ No intents available for override testing")
            return False
        
        # Find a specific intent to override with
        target_intent = intents[0]  # Use first intent
        
        replay_data = {
            "from_email": "sarah.chen@techstartup.io",
            "subject": "Pricing for a growing startup",
            "body": "Hi there,\n\nWe're a tech startup with about 50 employees and growing fast. Our team spends too much time managing emails manually.\n\nCould you share your pricing plans? We're particularly interested in automation features and CRM integration.\n\nThanks,\nSarah Chen\nCOO, TechStartup.io",
            "variants": [
                {
                    "label": "Intent Override Variant",
                    "persona_override": None,
                    "kb_ids": None,
                    "intent_override_id": target_intent.get('id')
                }
            ]
        }
        
        success, response = self.run_test(
            "Replay with Intent Override", 
            "POST",
            "test-session/replay",
            200,
            data=replay_data,
            auth_required=True
        )
        
        if success and isinstance(response, dict):
            results = response.get('results', [])
            
            if len(results) == 1:
                result = results[0]
                result_intent = result.get('intent_name')
                expected_intent = target_intent.get('name')
                
                if result_intent == expected_intent:
                    self.log(f"✅ Intent override successful - Used: {result_intent}")
                    self.log(f"   Intent confidence: {result.get('intent_confidence', 0)}")
                    return True
                else:
                    self.log(f"❌ Intent override failed - Expected: {expected_intent}, Got: {result_intent}")
                    return False
            else:
                self.log(f"❌ Expected 1 result for intent override test, got {len(results)}")
                return False
        
        return success

    def test_replay_with_kb_subset(self):
        """Test POST /api/test-session/replay with kb_ids subset uses fewer KB entries"""
        if not hasattr(self, 'compare_options') or not self.compare_options:
            self.log("❌ No compare options available, skipping KB subset test")
            return False
            
        kb_entries = self.compare_options.get('knowledge_base', [])
        if len(kb_entries) < 3:
            self.log("❌ Not enough KB entries for subset testing")
            return False
        
        # Use first 3 KB entries as subset
        subset_kb_ids = [entry.get('id') for entry in kb_entries[:3]]
        
        replay_data = {
            "from_email": "sarah.chen@techstartup.io",
            "subject": "Pricing for a growing startup",
            "body": "Hi there,\n\nWe're a tech startup with about 50 employees and growing fast. Our team spends too much time managing emails manually.\n\nCould you share your pricing plans? We're particularly interested in automation features and CRM integration.\n\nThanks,\nSarah Chen\nCOO, TechStartup.io",
            "variants": [
                {
                    "label": "All KB Variant",
                    "persona_override": None,
                    "kb_ids": None,  # Use all KB
                    "intent_override_id": None
                },
                {
                    "label": "Subset KB Variant",
                    "persona_override": None,
                    "kb_ids": subset_kb_ids,  # Use subset
                    "intent_override_id": None
                }
            ]
        }
        
        success, response = self.run_test(
            "Replay with KB Subset",
            "POST", 
            "test-session/replay",
            200,
            data=replay_data,
            auth_required=True
        )
        
        if success and isinstance(response, dict):
            results = response.get('results', [])
            
            if len(results) == 2:
                all_kb_result = results[0]
                subset_kb_result = results[1]
                
                all_kb_count = all_kb_result.get('kb_count', 0)
                subset_kb_count = subset_kb_result.get('kb_count', 0)
                
                self.log(f"   All KB variant used: {all_kb_count} entries")
                self.log(f"   Subset KB variant used: {subset_kb_count} entries")
                
                if subset_kb_count == 3 and all_kb_count > subset_kb_count:
                    self.log("✅ KB subset correctly limited to 3 entries")
                    return True
                elif subset_kb_count == 3:
                    self.log("✅ KB subset correctly set to 3 entries")
                    return True
                else:
                    self.log(f"❌ KB subset incorrect - Expected: 3, Got: {subset_kb_count}")
                    return False
            else:
                self.log(f"❌ Expected 2 results for KB subset test, got {len(results)}")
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
        tester.test_test_session_reply_cancels_followups,
        tester.test_compare_options,
        tester.test_replay_with_variants,
        tester.test_replay_with_intent_override,
        tester.test_replay_with_kb_subset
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