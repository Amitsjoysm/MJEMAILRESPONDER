"""
Interactive Multi-Turn Test Session API
Allows users to simulate complete email conversations with full visibility
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
from models.user import User
import uuid

from routes.auth_routes import get_current_user_from_token, get_db
from services.ai_agent_service import AIAgentService
from services.lead_nurturing_integration_service import LeadNurturingIntegrationService
from models.email import Email

router = APIRouter(prefix="/api/test-session", tags=["Test Session"])

class SendMessageRequest(BaseModel):
    """Request to send a message in test session"""
    session_id: Optional[str] = None  # Omit for new session
    from_email: str
    subject: str
    body: str
    is_reply: bool = False  # Is this a reply to previous message

class TestSessionResponse(BaseModel):
    """Response for test session"""
    session_id: str
    conversation_history: List[Dict[str, Any]]
    follow_ups: List[Dict[str, Any]]
    lead_info: Optional[Dict[str, Any]]
    calendar_events: List[Dict[str, Any]]
    agent_actions: List[Dict[str, Any]]
    summary: Dict[str, Any]
    reply_suggestions: List[Dict[str, Any]] = []
    processing_pipeline: List[Dict[str, Any]] = []


@router.get("/scenarios")
async def get_test_scenarios(user: User = Depends(get_current_user_from_token)):
    """Get preset test scenarios for quick testing"""
    return [
        {
            "id": "pricing_lead",
            "title": "Pricing Inquiry (Lead)",
            "description": "A potential customer asking about pricing and plans",
            "icon": "dollar",
            "category": "lead",
            "from_email": "sarah.chen@techstartup.io",
            "subject": "Pricing for a growing startup",
            "body": "Hi there,\n\nWe're a tech startup with about 50 employees and growing fast. Our team spends too much time managing emails manually.\n\nCould you share your pricing plans? We're particularly interested in automation features and CRM integration.\n\nThanks,\nSarah Chen\nCOO, TechStartup.io"
        },
        {
            "id": "demo_request",
            "title": "Demo Request (Lead)",
            "description": "Prospect requesting a product demo",
            "icon": "play",
            "category": "lead",
            "from_email": "james.wilson@enterprise.com",
            "subject": "Requesting a product demo",
            "body": "Hello,\n\nI head the operations team at Enterprise Corp (200+ employees). We've been looking for an AI-powered email solution and your product caught my attention.\n\nWould it be possible to schedule a demo? We'd like to see the intent classification and auto-response features in action.\n\nBest regards,\nJames Wilson\nVP Operations"
        },
        {
            "id": "meeting_schedule",
            "title": "Schedule Meeting",
            "description": "Someone requesting to schedule a meeting",
            "icon": "calendar",
            "category": "meeting",
            "from_email": "priya.kumar@partnerfirm.com",
            "subject": "Let's schedule a call next Tuesday",
            "body": "Hi,\n\nI'd love to discuss a potential partnership between our companies. Are you available next Tuesday at 2 PM IST for a 30-minute call?\n\nLooking forward to hearing from you.\n\nBest,\nPriya Kumar"
        },
        {
            "id": "meeting_reschedule",
            "title": "Reschedule Meeting",
            "description": "Request to change an existing meeting time",
            "icon": "clock",
            "category": "meeting",
            "from_email": "alex.rivera@client.co",
            "subject": "Need to reschedule our call",
            "body": "Hi,\n\nSomething came up and I won't be able to make our scheduled call. Would Wednesday at 3 PM work instead? Sorry for the inconvenience.\n\nThanks,\nAlex"
        },
        {
            "id": "support_issue",
            "title": "Support Request",
            "description": "A user reporting a problem or asking for help",
            "icon": "help",
            "category": "support",
            "from_email": "mike.thomas@userfirm.com",
            "subject": "Issue with email integration",
            "body": "Hello support team,\n\nI'm having trouble connecting my Gmail account. The OAuth flow keeps failing with a redirect error. I've tried multiple browsers but the issue persists.\n\nCan you help me troubleshoot this?\n\nThanks,\nMike Thomas"
        },
        {
            "id": "general_inquiry",
            "title": "General Question",
            "description": "General product or company inquiry",
            "icon": "info",
            "category": "general",
            "from_email": "lisa.park@curious.co",
            "subject": "Question about your AI capabilities",
            "body": "Hi,\n\nI came across your product and I'm curious about how the AI email classification works. Does it learn from user behavior over time? Also, what languages do you support?\n\nThanks,\nLisa Park"
        },
        {
            "id": "thank_you",
            "title": "Thank You / Positive Feedback",
            "description": "Customer sending appreciation or positive feedback",
            "icon": "heart",
            "category": "general",
            "from_email": "david.lee@happyclient.com",
            "subject": "Great experience with your tool!",
            "body": "Hey team,\n\nJust wanted to say thank you for the amazing product! Our response time has dropped from 4 hours to under 15 minutes since we started using your platform. The team loves it.\n\nKeep up the great work!\n\nDavid"
        },
        {
            "id": "qualification_answer",
            "title": "Lead Qualification Reply",
            "description": "Lead answering qualification questions",
            "icon": "check",
            "category": "lead",
            "from_email": "sarah.chen@techstartup.io",
            "subject": "Re: Pricing for a growing startup",
            "body": "Hi,\n\nThanks for the info! To answer your questions:\n\n- Team size handling emails: About 15 people across support and sales\n- Monthly email volume: Around 5,000-8,000 emails\n- Budget: We're flexible, looking at $200-500/month range\n\nWould love to see a demo if possible!\n\nSarah"
        }
    ]

@router.post("/send-message", response_model=TestSessionResponse)
async def send_test_message(
    request: SendMessageRequest,
    user: User = Depends(get_current_user_from_token),
    db = Depends(get_db)
):
    """
    Send a message in test session and get complete response with all agent actions
    
    This simulates the complete production flow:
    1. Email received
    2. Intent classification
    3. Lead processing (if applicable)
    4. Draft generation
    5. Validation
    6. Follow-up creation/cancellation
    7. Calendar event creation (if meeting)
    """
    
    user_id = user.id
    
    try:
        # Get or create session
        session_id = request.session_id or str(uuid.uuid4())
        
        # Get session data
        test_sessions = db['test_sessions']
        session_data = await test_sessions.find_one({"session_id": session_id, "user_id": user_id})
        
        if not session_data:
            # Create new session
            thread_id = f"test_thread_{uuid.uuid4().hex[:8]}"
            session_data = {
                "session_id": session_id,
                "user_id": user_id,
                "thread_id": thread_id,
                "from_email": request.from_email,
                "conversation": [],
                "follow_ups": [],
                "lead_id": None,
                "calendar_events": [],
                "agent_actions": [],
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await test_sessions.insert_one(session_data)
        
        thread_id = session_data['thread_id']
        
        # Create test email
        email_id = f"test_{uuid.uuid4().hex[:8]}"
        
        # Get or create mock email account
        email_account = await db.email_accounts.find_one({
            "user_id": user_id,
            "is_active": True
        })
        
        if not email_account:
            email_account_id = str(uuid.uuid4())
            mock_account = {
                "id": email_account_id,
                "user_id": user_id,
                "provider": "test",
                "email": "test@example.com",
                "is_active": True,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await db.email_accounts.insert_one(mock_account)
        else:
            email_account_id = email_account['id']
        
        test_email = Email(
            id=email_id,
            user_id=user_id,
            email_account_id=email_account_id,
            message_id=f"<{email_id}@test.com>",
            thread_id=thread_id,
            from_email=request.from_email,
            to_email=["test@example.com"],
            subject=request.subject if not request.is_reply else f"Re: {request.subject}",
            body=request.body,
            received_at=datetime.now(timezone.utc).isoformat(),
            status="pending"
        )
        
        await db.emails.insert_one(test_email.model_dump())
        
        # Add to conversation history
        conversation_entry = {
            "email_id": email_id,
            "direction": "inbound",
            "from": request.from_email,
            "to": "test@example.com",
            "subject": test_email.subject,
            "body": request.body,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        # STEP 1: Intent Classification
        ai_service = AIAgentService(db)
        intent_id, confidence, intent_doc = await ai_service.classify_intent(test_email, user_id)
        
        intent_action = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "action": "intent_classified",
            "details": {
                "intent": intent_doc.get('name') if intent_doc else "No match",
                "confidence": round(confidence * 100, 1),
                "is_lead": intent_doc.get('is_inbound_lead', False) if intent_doc else False
            }
        }
        
        # STEP 2: Lead Processing (if applicable)
        lead_id = session_data.get('lead_id')
        questions_to_ask = []
        lead_action = None
        
        if intent_doc and intent_doc.get('is_inbound_lead'):
            integration_service = LeadNurturingIntegrationService(db)
            
            # Build thread context for lead processing (role/content format)
            lead_thread_context = []
            for msg in session_data.get('conversation', []):
                lead_thread_context.append({
                    "role": "user" if msg['direction'] == "inbound" else "assistant",
                    "content": msg['body']
                })
            
            should_create, lead_stage, questions, returned_lead_id = await integration_service.process_lead_email(
                user_id=user_id,
                email_id=email_id,
                email_content=request.body,
                from_email=request.from_email,
                intent_doc=intent_doc,
                thread_context=lead_thread_context
            )
            
            # Update lead_id in session
            if returned_lead_id:
                lead_id = returned_lead_id
            
            questions_to_ask = questions or []
            
            # Get lead details
            if lead_id:
                lead_doc = await db.inbound_leads.find_one({"id": lead_id})
                if lead_doc:
                    lead_action = {
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "action": "lead_processed",
                        "details": {
                            "lead_id": lead_id,
                            "stage": lead_doc.get('stage'),
                            "score": lead_doc.get('qualification_score', 0),
                            "attempt": lead_doc.get('qualification_attempt', 0),
                            "questions_to_ask": questions_to_ask,  # Return actual questions list
                            "should_create_inbound": should_create
                        }
                    }
        
        # STEP 3: Cancel follow-ups if this is a reply
        cancelled_followups = []
        if request.is_reply and session_data.get('follow_ups'):
            for followup_id in session_data['follow_ups']:
                # Mark as cancelled
                cancelled_followups.append({
                    "followup_id": followup_id,
                    "status": "cancelled",
                    "reason": "Reply received in thread",
                    "cancelled_at": datetime.now(timezone.utc).isoformat()
                })
            
            if cancelled_followups:
                cancellation_action = {
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "action": "followups_cancelled",
                    "details": {
                        "count": len(cancelled_followups),
                        "reason": "Reply received in thread",
                        "followup_ids": [f['followup_id'] for f in cancelled_followups]
                    }
                }
                session_data.setdefault('agent_actions', []).append(cancellation_action)
        
        # STEP 4: Meeting Detection
        is_meeting, meeting_confidence, meeting_details = await ai_service.detect_meeting(
            test_email,
            thread_context=[]
        )
        
        meeting_action = None
        calendar_event = None
        
        if is_meeting and meeting_confidence > 0.5:
            # Simulate calendar event creation
            event_id = str(uuid.uuid4())
            
            calendar_event = {
                "event_id": event_id,
                "title": meeting_details.get('title', 'Meeting'),
                "start_time": meeting_details.get('start_time'),
                "duration": meeting_details.get('duration', 60),
                "attendees": [request.from_email, "test@example.com"],
                "meet_link": f"https://meet.google.com/test-{uuid.uuid4().hex[:8]}",
                "reminder_time": "1 hour before",
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            
            meeting_action = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "action": "meeting_detected",
                "details": {
                    "detected": True,
                    "confidence": round(meeting_confidence * 100, 1),
                    **meeting_details,
                    "calendar_event_id": event_id
                }
            }
        
        # STEP 5: Draft Generation
        # Build thread context for draft generation (from/subject/body format)
        draft_thread_context = []
        for msg in session_data.get('conversation', []):
            draft_thread_context.append({
                "from": msg.get('from'),
                "to": msg.get('to'),
                "subject": msg.get('subject'),
                "body": msg.get('body'),
                "received_at": msg.get('timestamp'),
                "draft_sent": msg.get('draft_sent') if msg['direction'] == 'outbound' else None
            })
        
        draft, tokens = await ai_service.generate_draft(
            email=test_email,
            user_id=user_id,
            intent_id=intent_id,
            thread_context=draft_thread_context,
            nurturing_questions=questions_to_ask if questions_to_ask else None,
            calendar_event=calendar_event if calendar_event else None,
            meeting_info={
                "detected": is_meeting,
                "confidence": meeting_confidence,
                "details": meeting_details
            } if is_meeting else None
        )
        
        draft_action = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "action": "draft_generated",
            "details": {
                "draft": draft,
                "tokens_used": tokens,
                "length": len(draft),
                "includes_questions": len(questions_to_ask) > 0,
                "includes_calendar": calendar_event is not None
            }
        }
        
        # STEP 6: Draft Validation
        is_valid, validation_issues, validation_tokens = await ai_service.validate_draft(
            draft=draft,
            original_email=test_email,
            thread_context=draft_thread_context
        )
        
        validation_action = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "action": "draft_validated",
            "details": {
                "valid": is_valid,
                "issues": validation_issues if validation_issues else []
            }
        }
        
        # STEP 7: Create new follow-ups
        # Only create follow-ups if:
        # 1. Draft is valid
        # 2. Lead is still awaiting info (not qualified/unqualified)
        # 3. OR no lead processing (non-lead emails)
        new_followups = []
        
        # Check lead stage if lead exists
        lead_stage = None
        if lead_id:
            lead_doc = await db.inbound_leads.find_one({"id": lead_id})
            if lead_doc:
                lead_stage = lead_doc.get('stage')
        
        should_create_followups = is_valid and (
            not lead_id or  # No lead (non-lead email)
            lead_stage == 'awaiting_info'  # Lead needs more info
        )
        
        if should_create_followups:
            for days in [2, 4, 6]:
                followup_id = str(uuid.uuid4())
                scheduled_date = (datetime.now(timezone.utc) + timedelta(days=days))
                
                new_followups.append({
                    "followup_id": followup_id,
                    "scheduled_at": scheduled_date.isoformat(),
                    "scheduled_date": scheduled_date.strftime('%Y-%m-%d'),
                    "days_from_now": days,
                    "status": "pending",
                    "thread_id": thread_id
                })
            
            followup_action = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "action": "followups_created",
                "details": {
                    "count": len(new_followups),
                    "schedule": [f['scheduled_date'] for f in new_followups],
                    "followup_ids": [f['followup_id'] for f in new_followups]
                }
            }
        
        # Add response to conversation
        response_entry = {
            "email_id": f"response_{email_id}",
            "direction": "outbound",
            "from": "test@example.com",
            "to": request.from_email,
            "subject": f"Re: {request.subject}",
            "body": draft,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        # Update session
        updated_conversation = session_data.get('conversation', []) + [conversation_entry, response_entry]
        updated_actions = session_data.get('agent_actions', [])
        
        # Add all actions
        updated_actions.append(intent_action)
        if lead_action:
            updated_actions.append(lead_action)
        if cancelled_followups:
            updated_actions.append(cancellation_action)
        if meeting_action:
            updated_actions.append(meeting_action)
        updated_actions.append(draft_action)
        updated_actions.append(validation_action)
        if is_valid and new_followups:
            updated_actions.append(followup_action)
        
        # Build updated follow-ups list (cancelled + new)
        all_followups = cancelled_followups + new_followups
        
        # Add calendar event if created (handle reschedule - remove old events)
        updated_calendar = session_data.get('calendar_events', [])
        if calendar_event:
            is_reschedule = meeting_details.get('is_reschedule', False) if meeting_details else False
            if is_reschedule and updated_calendar:
                # Mark old events as cancelled
                cancelled_events = []
                for old_ev in updated_calendar:
                    old_ev['status'] = 'cancelled'
                    old_ev['cancelled_reason'] = 'rescheduled'
                    cancelled_events.append(old_ev)
                updated_calendar = cancelled_events
                # Log the cancellation
                updated_actions.append({
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "action": "old_events_cancelled",
                    "details": {
                        "count": len(cancelled_events),
                        "reason": "Meeting rescheduled",
                        "events": [{"title": e.get("title"), "start_time": e.get("start_time")} for e in cancelled_events]
                    }
                })
            updated_calendar.append(calendar_event)
        
        # Update session in DB
        await test_sessions.update_one(
            {"session_id": session_id},
            {"$set": {
                "conversation": updated_conversation,
                "follow_ups": [f['followup_id'] for f in new_followups],  # Only track active ones
                "lead_id": lead_id,
                "calendar_events": updated_calendar,
                "agent_actions": updated_actions,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        # Get lead info
        lead_info = None
        if lead_id:
            lead_doc = await db.inbound_leads.find_one({"id": lead_id})
            if lead_doc:
                lead_info = {
                    "lead_id": lead_id,
                    "stage": lead_doc.get('stage'),
                    "score": lead_doc.get('qualification_score', 0),
                    "attempt": lead_doc.get('qualification_attempt', 0),
                    "nurturing_exchanges": lead_doc.get('nurturing_exchanges_count', 0),
                    "questions_asked": len(lead_doc.get('nurturing_questions_asked', [])),
                    "qualification_checked": lead_doc.get('qualification_checked', False),
                    "qualification_reasons": lead_doc.get('qualification_reasons', [])
                }
        
        # Build processing pipeline
        processing_pipeline = []
        pipeline_steps = [
            ("receive", "Email Received", f"From {request.from_email}", True),
            ("classify", "Intent Classified", intent_doc.get('name', 'Unknown') if intent_doc else 'No match', intent_doc is not None),
        ]
        if intent_doc and intent_doc.get('is_inbound_lead'):
            pipeline_steps.append(("lead", "Lead Processed", f"Stage: {lead_info['stage'] if lead_info else 'new'}", lead_action is not None))
        if request.is_reply:
            pipeline_steps.append(("cancel_followups", "Follow-ups Cancelled", f"{len(cancelled_followups)} cancelled", len(cancelled_followups) > 0))
        pipeline_steps.append(("meeting", "Meeting Detection", f"{'Detected' if is_meeting else 'None'}{' (Reschedule)' if is_meeting and meeting_details and meeting_details.get('is_reschedule') else ''}", True))
        pipeline_steps.append(("draft", "Draft Generated", f"{len(draft)} chars", len(draft) > 0))
        pipeline_steps.append(("validate", "Draft Validated", f"{'Passed' if is_valid else 'Issues found'}", True))
        if new_followups:
            pipeline_steps.append(("followups", "Follow-ups Created", f"{len(new_followups)} scheduled", True))
        if calendar_event:
            pipeline_steps.append(("calendar", "Calendar Event Created", calendar_event.get('title', 'Meeting'), True))

        for step_id, label, detail, success in pipeline_steps:
            processing_pipeline.append({
                "step_id": step_id,
                "label": label,
                "detail": detail,
                "success": success
            })

        # Build reply suggestions based on context
        reply_suggestions = []
        if lead_info and lead_info.get('stage') == 'awaiting_info':
            reply_suggestions.append({
                "id": "answer_qual",
                "label": "Answer Qualification Questions",
                "body": "Company size: 75 employees\nBudget: $200-500/month\nIndustry: Technology/SaaS\nTimeline: Starting next quarter",
                "icon": "clipboard"
            })
        if not calendar_event:
            reply_suggestions.append({
                "id": "schedule_meeting",
                "label": "Schedule a Meeting",
                "body": "Sounds great! Can we schedule a call next Tuesday at 2 PM to discuss further? A 30-minute call would be perfect.",
                "icon": "calendar"
            })
            reply_suggestions.append({
                "id": "reschedule",
                "label": "Reschedule Meeting",
                "body": "Actually, I need to reschedule. Would Wednesday at 3 PM work instead?",
                "icon": "clock"
            })
        reply_suggestions.append({
            "id": "positive",
            "label": "Positive Reply",
            "body": "Thanks for the detailed information! This is exactly what we were looking for. Let's move forward.",
            "icon": "thumbs-up"
        })
        reply_suggestions.append({
            "id": "more_info",
            "label": "Ask for More Info",
            "body": "Thanks! Could you share more details about the integration capabilities and onboarding process?",
            "icon": "help"
        })
        reply_suggestions.append({
            "id": "not_interested",
            "label": "Not Interested",
            "body": "Thank you for the information, but this isn't quite what we're looking for right now. We'll keep you in mind for the future.",
            "icon": "x"
        })

        # Build summary
        summary = {
            "total_messages": len(updated_conversation),
            "active_followups": len(new_followups),
            "cancelled_followups": len(cancelled_followups),
            "calendar_events": len(updated_calendar),
            "lead_stage": lead_info['stage'] if lead_info else None,
            "lead_score": lead_info['score'] if lead_info else None
        }
        
        return TestSessionResponse(
            session_id=session_id,
            conversation_history=updated_conversation,
            follow_ups=all_followups,
            lead_info=lead_info,
            calendar_events=updated_calendar,
            agent_actions=updated_actions,
            summary=summary,
            reply_suggestions=reply_suggestions,
            processing_pipeline=processing_pipeline
        )
        
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        
        # On rate limit, return partial result with the received email visible
        if "429" in str(e):
            # Build minimal session with just the inbound email
            if 'session_id' in dir() and session_id:
                inbound_msg = {
                    "direction": "inbound",
                    "from": request.from_email,
                    "to": "you",
                    "subject": request.subject,
                    "body": request.body,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
                rate_limit_msg = {
                    "direction": "outbound",
                    "from": "AI Assistant",
                    "to": request.from_email,
                    "subject": f"Re: {request.subject}",
                    "body": "AI API rate limit reached. The daily token quota has been exhausted. Please try again later when the quota resets.",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
                return TestSessionResponse(
                    session_id=session_id,
                    conversation_history=[inbound_msg, rate_limit_msg],
                    follow_ups=[],
                    lead_info=None,
                    calendar_events=[],
                    agent_actions=[{
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "action": "rate_limited",
                        "details": {"error": "AI API daily token quota exhausted", "retry_after": "Wait for quota reset"}
                    }],
                    summary={"total_messages": 2, "active_followups": 0, "cancelled_followups": 0, "calendar_events": 0, "lead_stage": None, "lead_score": None},
                    reply_suggestions=[],
                    processing_pipeline=[
                        {"step_id": "receive", "label": "Email Received", "detail": f"From {request.from_email}", "success": True},
                        {"step_id": "rate_limit", "label": "Rate Limited", "detail": "AI API quota exhausted", "success": False}
                    ]
                )
        raise HTTPException(status_code=500, detail=f"Test session error: {str(e)}")

@router.delete("/session/{session_id}")
async def delete_test_session(
    session_id: str,
    user: User = Depends(get_current_user_from_token),
    db = Depends(get_db)
):
    """Delete test session and cleanup all test data"""
    
    user_id = user.id
    
    try:
        # Get session
        test_sessions = db['test_sessions']
        session = await test_sessions.find_one({"session_id": session_id, "user_id": user_id})
        
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Delete test emails
        email_ids = [msg['email_id'] for msg in session.get('conversation', []) if msg.get('email_id')]
        if email_ids:
            await db.emails.delete_many({"id": {"$in": email_ids}})
        
        # Delete test lead
        if session.get('lead_id'):
            await db.inbound_leads.delete_many({"id": session['lead_id']})
        
        # Delete session
        await test_sessions.delete_one({"session_id": session_id})
        
        return {"message": "Test session deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/session/{session_id}", response_model=TestSessionResponse)
async def get_test_session(
    session_id: str,
    user: User = Depends(get_current_user_from_token),
    db = Depends(get_db)
):
    """Get existing test session"""
    
    user_id = user.id
    
    try:
        test_sessions = db['test_sessions']
        session = await test_sessions.find_one({"session_id": session_id, "user_id": user_id})
        
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Get lead info
        lead_info = None
        if session.get('lead_id'):
            lead_doc = await db.inbound_leads.find_one({"id": session['lead_id']})
            if lead_doc:
                lead_info = {
                    "lead_id": session['lead_id'],
                    "stage": lead_doc.get('stage'),
                    "score": lead_doc.get('qualification_score', 0),
                    "attempt": lead_doc.get('qualification_attempt', 0),
                    "nurturing_exchanges": lead_doc.get('nurturing_exchanges_count', 0),
                    "questions_asked": len(lead_doc.get('nurturing_questions_asked', [])),
                    "qualification_checked": lead_doc.get('qualification_checked', False)
                }
        
        # Build follow-ups from actions
        follow_ups = []
        for action in session.get('agent_actions', []):
            if action['action'] == 'followups_created':
                followup_ids = action['details'].get('followup_ids', [])
                schedule = action['details'].get('schedule', [])
                for i, fid in enumerate(followup_ids):
                    follow_ups.append({
                        "followup_id": fid,
                        "scheduled_date": schedule[i] if i < len(schedule) else "N/A",
                        "status": "pending"
                    })
            elif action['action'] == 'followups_cancelled':
                for fid in action['details'].get('followup_ids', []):
                    # Find and update
                    for fu in follow_ups:
                        if fu['followup_id'] == fid:
                            fu['status'] = 'cancelled'
        
        summary = {
            "total_messages": len(session.get('conversation', [])),
            "active_followups": len([f for f in follow_ups if f['status'] == 'pending']),
            "cancelled_followups": len([f for f in follow_ups if f['status'] == 'cancelled']),
            "calendar_events": len(session.get('calendar_events', [])),
            "lead_stage": lead_info['stage'] if lead_info else None,
            "lead_score": lead_info['score'] if lead_info else None
        }
        
        return TestSessionResponse(
            session_id=session_id,
            conversation_history=session.get('conversation', []),
            follow_ups=follow_ups,
            lead_info=lead_info,
            calendar_events=session.get('calendar_events', []),
            agent_actions=session.get('agent_actions', []),
            summary=summary
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))



# ============================================================================
# REPLAY & COMPARE FEATURE
# ============================================================================

class ReplayVariant(BaseModel):
    """A single variant configuration for replay"""
    label: str = "Variant"
    persona_override: Optional[str] = None  # Custom persona text, None = use default
    kb_ids: Optional[List[str]] = None       # Specific KB entry IDs, None = use all
    intent_override_id: Optional[str] = None # Override intent, None = auto-classify

class ReplayRequest(BaseModel):
    """Request to replay an email with different configurations"""
    from_email: str
    subject: str
    body: str
    variants: List[ReplayVariant]  # 2-4 variants to compare

class ReplayResult(BaseModel):
    """Result of a single replay variant"""
    label: str
    persona_used: Optional[str]
    kb_count: int
    intent_name: str
    intent_confidence: float
    is_meeting: bool
    meeting_confidence: float
    draft: str
    draft_length: int
    is_valid: bool
    validation_issues: List[str]
    processing_steps: List[Dict[str, Any]]
    tokens_used: int

class ReplayCompareResponse(BaseModel):
    """Response for replay comparison"""
    email_subject: str
    email_from: str
    results: List[ReplayResult]

@router.get("/compare-options")
async def get_compare_options(
    user: User = Depends(get_current_user_from_token),
    db=Depends(get_db)
):
    """Get available options for Replay & Compare configuration"""
    user_id = user.id

    # Get KB entries
    kb_entries = await db.knowledge_base.find(
        {"user_id": user_id, "is_active": True},
        {"_id": 0, "id": 1, "title": 1, "category": 1, "content": 1}
    ).to_list(100)

    # Get intents
    intents = await db.intents.find(
        {"user_id": user_id, "is_active": True},
        {"_id": 0, "id": 1, "name": 1, "description": 1, "is_inbound_lead": 1, "is_default": 1}
    ).to_list(50)

    # Get user persona
    user_doc = await db.users.find_one({"id": user_id}, {"_id": 0, "persona": 1})
    current_persona = user_doc.get("persona", "") if user_doc else ""

    # Preset personas for quick testing
    preset_personas = [
        {
            "id": "friendly",
            "label": "Friendly & Casual",
            "text": "You are warm, approachable, and use a casual tone. Use first names, contractions, and keep things light. End with something positive."
        },
        {
            "id": "formal",
            "label": "Formal & Corporate",
            "text": "You are highly professional and formal. Use complete sentences, proper titles, and maintain a corporate tone. Avoid slang or casual language."
        },
        {
            "id": "concise",
            "label": "Ultra Concise",
            "text": "You are extremely brief and to-the-point. No fluff, no pleasantries beyond a quick greeting. Answer in 2-3 sentences maximum."
        },
        {
            "id": "consultative",
            "label": "Consultative Expert",
            "text": "You are a trusted advisor. Ask clarifying questions, provide expert insights, and guide the conversation toward the best solution. Show deep domain expertise."
        },
        {
            "id": "enthusiastic",
            "label": "Enthusiastic & Energetic",
            "text": "You are highly enthusiastic and passionate about helping. Use exclamation points sparingly but effectively. Show genuine excitement about the prospect's needs."
        }
    ]

    return {
        "knowledge_base": kb_entries,
        "intents": intents,
        "current_persona": current_persona,
        "preset_personas": preset_personas
    }


@router.post("/replay", response_model=ReplayCompareResponse)
async def replay_and_compare(
    request: ReplayRequest,
    user: User = Depends(get_current_user_from_token),
    db=Depends(get_db)
):
    """
    Replay the same email through multiple AI configurations and compare results.
    Each variant can have different persona, KB subset, or intent override.
    """
    user_id = user.id

    if len(request.variants) < 1 or len(request.variants) > 4:
        raise HTTPException(status_code=400, detail="Provide 1-4 variants")

    # Create test email object
    email_id = f"replay_{uuid.uuid4().hex[:8]}"
    test_email = Email(
        id=email_id,
        user_id=user_id,
        email_account_id="replay-test",
        message_id=f"<{email_id}@replay.test>",
        thread_id=f"replay_{uuid.uuid4().hex[:8]}",
        from_email=request.from_email,
        to_email=["test@example.com"],
        subject=request.subject,
        body=request.body,
        received_at=datetime.now(timezone.utc).isoformat(),
        status="pending"
    )

    results = []

    # Pre-compute shared data: auto-classify intent and detect meeting ONCE, reuse across variants
    ai_service_shared = AIAgentService(db)
    cached_auto_intent = None
    cached_meeting = None
    rate_limited = False

    # Auto-classify intent (shared across variants without override)
    for attempt in range(3):
        try:
            auto_intent_id, auto_confidence, auto_intent_doc = await ai_service_shared.classify_intent(test_email, user_id)
            cached_auto_intent = (auto_intent_id, auto_confidence, auto_intent_doc)
            break
        except Exception as e:
            if "429" in str(e) and attempt < 2:
                import asyncio
                await asyncio.sleep(4 * (attempt + 1))
            else:
                if "429" in str(e):
                    rate_limited = True
                cached_auto_intent = (None, 0.0, None)
                break

    import asyncio
    await asyncio.sleep(2)

    # Detect meeting (shared)
    for attempt in range(3):
        try:
            is_mtg, mtg_conf, mtg_details = await ai_service_shared.detect_meeting(test_email, thread_context=[])
            cached_meeting = (is_mtg, mtg_conf, mtg_details)
            break
        except Exception as e:
            if "429" in str(e) and attempt < 2:
                await asyncio.sleep(4 * (attempt + 1))
            else:
                if "429" in str(e):
                    rate_limited = True
                cached_meeting = (False, 0.0, {})
                break

    if rate_limited:
        raise HTTPException(
            status_code=429,
            detail="AI API rate limit reached. The Groq free tier has a daily token limit. Please try again later or upgrade to a higher tier."
        )

    for idx, variant in enumerate(request.variants):
        # Add delay between variants to avoid API rate limits
        if idx > 0:
            await asyncio.sleep(4)
        
        try:
            steps = []
            tokens = 0

            ai_service = AIAgentService(db)

            # STEP 1: Intent Classification (override or use cached)
            if variant.intent_override_id:
                intent_doc = await db.intents.find_one({"id": variant.intent_override_id, "user_id": user_id})
                if not intent_doc:
                    raise HTTPException(status_code=400, detail=f"Intent {variant.intent_override_id} not found")
                intent_id = intent_doc["id"]
                confidence = 1.0
                steps.append({"step": "intent", "detail": f"Override: {intent_doc['name']}", "success": True})
            else:
                intent_id, confidence, intent_doc = cached_auto_intent
                steps.append({
                    "step": "intent",
                    "detail": f"{intent_doc.get('name', 'Unknown') if intent_doc else 'None'} ({confidence:.0%})",
                    "success": intent_doc is not None
                })

            # STEP 2: Meeting Detection (use cached)
            is_meeting, meeting_conf, meeting_details = cached_meeting
            steps.append({"step": "meeting", "detail": f"{'Detected' if is_meeting else 'None'} ({meeting_conf:.0%})", "success": True})

            # STEP 3: Draft Generation with overrides
            # Temporarily override persona and KB in the ai_service context
            original_get_context = ai_service._get_draft_context

            async def _patched_context(uid, account_id, iid):
                ctx = await original_get_context(uid, account_id, iid)

                # Override persona if specified
                if variant.persona_override is not None:
                    ctx['persona'] = variant.persona_override if variant.persona_override else None

                # Override KB if specific IDs provided
                if variant.kb_ids is not None:
                    if len(variant.kb_ids) == 0:
                        ctx['knowledge_base'] = []
                    else:
                        filtered = [kb for kb in ctx['knowledge_base'] if kb.get('id') in variant.kb_ids]
                        ctx['knowledge_base'] = filtered

                return ctx

            ai_service._get_draft_context = _patched_context

            # Generate draft with retry for rate limits
            draft = ""
            draft_tokens = 0
            for attempt in range(3):
                try:
                    draft, draft_tokens = await ai_service.generate_draft(
                        email=test_email,
                        user_id=user_id,
                        intent_id=intent_id,
                        thread_context=[],
                        meeting_info={"detected": is_meeting, "confidence": meeting_conf, "details": meeting_details} if is_meeting else None
                    )
                    break
                except Exception as gen_err:
                    if "429" in str(gen_err) and attempt < 2:
                        import asyncio
                        await asyncio.sleep(3 * (attempt + 1))
                    else:
                        raise
            tokens += draft_tokens
            steps.append({"step": "draft", "detail": f"{len(draft)} chars", "success": len(draft) > 0})

            # STEP 4: Validation with retry
            is_valid = True
            issues = []
            val_tokens = 0
            if draft:
                for attempt in range(3):
                    try:
                        is_valid, issues, val_tokens = await ai_service.validate_draft(draft, test_email, thread_context=[])
                        break
                    except Exception as val_err:
                        if "429" in str(val_err) and attempt < 2:
                            import asyncio
                            await asyncio.sleep(3 * (attempt + 1))
                        else:
                            raise
            tokens += val_tokens
            steps.append({"step": "validate", "detail": f"{'Passed' if is_valid else 'Failed'}", "success": is_valid})

            # Determine persona used
            persona_used = variant.persona_override if variant.persona_override is not None else "(default)"

            # Determine KB count
            if variant.kb_ids is not None:
                kb_count = len(variant.kb_ids)
            else:
                all_kb = await db.knowledge_base.count_documents({"user_id": user_id, "is_active": True})
                kb_count = all_kb

            results.append(ReplayResult(
                label=variant.label,
                persona_used=persona_used,
                kb_count=kb_count,
                intent_name=intent_doc.get('name', 'Unknown') if intent_doc else 'Unknown',
                intent_confidence=round(confidence, 2),
                is_meeting=is_meeting,
                meeting_confidence=round(meeting_conf, 2),
                draft=draft,
                draft_length=len(draft),
                is_valid=is_valid,
                validation_issues=issues or [],
                processing_steps=steps,
                tokens_used=tokens
            ))

        except HTTPException:
            raise
        except Exception as e:
            results.append(ReplayResult(
                label=variant.label,
                persona_used=variant.persona_override or "(default)",
                kb_count=0,
                intent_name="Error",
                intent_confidence=0.0,
                is_meeting=False,
                meeting_confidence=0.0,
                draft=f"Error: {str(e)}",
                draft_length=0,
                is_valid=False,
                validation_issues=[str(e)],
                processing_steps=[{"step": "error", "detail": str(e), "success": False}],
                tokens_used=0
            ))

    return ReplayCompareResponse(
        email_subject=request.subject,
        email_from=request.from_email,
        results=results
    )
