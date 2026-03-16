#!/usr/bin/env python3
"""
Comprehensive seed data for the AI Email Assistant app.
Creates user, intents, knowledge base, campaign templates, contacts,
contact lists, lead qualification criteria, lead nurturing config, and sample leads.
"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime, timezone, timedelta
from passlib.context import CryptContext
import uuid

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

async def seed():
    client = AsyncIOMotorClient("mongodb://localhost:27017")
    db = client.email_assistant_db

    # ── 1. Create or update the user ──────────────────────────────
    user_email = "amits.joys@gmail.com"
    password_hash = pwd_context.hash("ij@123")

    existing = await db.users.find_one({"email": user_email})
    if existing:
        user_id = existing["id"]
        await db.users.update_one({"email": user_email}, {"$set": {
            "password_hash": password_hash,
            "is_active": True,
            "role": "admin",
            "full_name": "Amit S",
            "updated_at": datetime.now(timezone.utc).isoformat()
        }})
        print(f"Updated existing user: {user_email} (ID: {user_id})")
    else:
        user_id = str(uuid.uuid4())
        user_doc = {
            "id": user_id,
            "email": user_email,
            "password_hash": password_hash,
            "full_name": "Amit S",
            "quota": 100,
            "quota_used": 0,
            "quota_reset_date": datetime.now(timezone.utc).isoformat(),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "role": "admin",
            "is_active": True,
            "hubspot_enabled": False,
            "hubspot_connected": False,
            "hubspot_auto_sync": False,
            "global_lead_qualification_enabled": True,
            "global_lead_nurturing_enabled": True,
            "timezone": "Asia/Kolkata",
            "working_hours_start": "09:00",
            "working_hours_end": "18:00",
            "working_days": [1, 2, 3, 4, 5]
        }
        await db.users.insert_one(user_doc)
        print(f"Created user: {user_email} (ID: {user_id})")

    now = datetime.now(timezone.utc).isoformat()

    # ── 2. Seed Intents ───────────────────────────────────────────
    await db.intents.delete_many({"user_id": user_id})
    intents = [
        {
            "id": str(uuid.uuid4()), "user_id": user_id,
            "name": "Meeting Request",
            "description": "Handle meeting scheduling requests",
            "keywords": ["meeting", "schedule", "meet", "call", "discussion", "chat", "catch up", "sync", "connect"],
            "prompt": "You are responding to a meeting request. Be professional and accommodating. Suggest available times or confirm the proposed meeting time.",
            "priority": 10, "auto_send": True, "is_inbound_lead": False, "is_default": False, "is_active": True,
            "enable_lead_qualification": False, "enable_lead_nurturing": False,
            "created_at": now, "updated_at": now
        },
        {
            "id": str(uuid.uuid4()), "user_id": user_id,
            "name": "Meeting Reschedule",
            "description": "Handle meeting rescheduling requests",
            "keywords": ["reschedule", "change meeting", "different time", "postpone", "move meeting", "another time"],
            "prompt": "You are responding to a meeting reschedule request. Be understanding and flexible.",
            "priority": 9, "auto_send": True, "is_inbound_lead": False, "is_default": False, "is_active": True,
            "enable_lead_qualification": False, "enable_lead_nurturing": False,
            "created_at": now, "updated_at": now
        },
        {
            "id": str(uuid.uuid4()), "user_id": user_id,
            "name": "Support Request",
            "description": "Handle support and help requests",
            "keywords": ["help", "issue", "problem", "error", "bug", "not working", "support", "assistance"],
            "prompt": "You are responding to a support request. Be helpful and empathetic. Acknowledge the issue and provide clear guidance.",
            "priority": 8, "auto_send": True, "is_inbound_lead": False, "is_default": False, "is_active": True,
            "enable_lead_qualification": False, "enable_lead_nurturing": False,
            "created_at": now, "updated_at": now
        },
        {
            "id": str(uuid.uuid4()), "user_id": user_id,
            "name": "Demo Request",
            "description": "Handle demo and trial requests (lead intent)",
            "keywords": ["demo", "trial", "test", "try", "demonstration", "preview", "show me"],
            "prompt": "You are responding to a demo request. Be enthusiastic and helpful. Offer to schedule a demo session.",
            "priority": 8, "auto_send": True, "is_inbound_lead": True, "is_default": False, "is_active": True,
            "enable_lead_qualification": True, "enable_lead_nurturing": True,
            "created_at": now, "updated_at": now
        },
        {
            "id": str(uuid.uuid4()), "user_id": user_id,
            "name": "Pricing Request",
            "description": "Handle pricing and cost inquiries (lead intent)",
            "keywords": ["pricing", "price", "cost", "how much", "fee", "payment", "plan", "subscription"],
            "prompt": "You are responding to a pricing inquiry. Be clear and transparent. Reference the pricing knowledge base.",
            "priority": 7, "auto_send": True, "is_inbound_lead": True, "is_default": False, "is_active": True,
            "enable_lead_qualification": True, "enable_lead_nurturing": True,
            "created_at": now, "updated_at": now
        },
        {
            "id": str(uuid.uuid4()), "user_id": user_id,
            "name": "General Inquiry",
            "description": "Handle general questions and information requests",
            "keywords": ["question", "inquiry", "information", "tell me", "explain", "how does", "what is"],
            "prompt": "You are responding to a general inquiry. Be informative and friendly.",
            "priority": 5, "auto_send": True, "is_inbound_lead": False, "is_default": False, "is_active": True,
            "enable_lead_qualification": False, "enable_lead_nurturing": False,
            "created_at": now, "updated_at": now
        },
        {
            "id": str(uuid.uuid4()), "user_id": user_id,
            "name": "Thank You",
            "description": "Handle thank you messages and positive feedback",
            "keywords": ["thank", "thanks", "appreciate", "grateful", "awesome", "great", "excellent"],
            "prompt": "You are responding to a thank you message. Be warm and appreciative.",
            "priority": 4, "auto_send": True, "is_inbound_lead": False, "is_default": False, "is_active": True,
            "enable_lead_qualification": False, "enable_lead_nurturing": False,
            "created_at": now, "updated_at": now
        },
        {
            "id": str(uuid.uuid4()), "user_id": user_id,
            "name": "Default Response",
            "description": "Default response for emails that don't match any specific intent",
            "keywords": [],
            "prompt": "You are responding to an email that doesn't clearly match a specific category. Be professional and helpful.",
            "priority": 1, "auto_send": True, "is_inbound_lead": False, "is_default": True, "is_active": True,
            "enable_lead_qualification": False, "enable_lead_nurturing": False,
            "created_at": now, "updated_at": now
        }
    ]
    res = await db.intents.insert_many(intents)
    print(f"Seeded {len(res.inserted_ids)} intents")

    # ── 3. Seed Knowledge Base ────────────────────────────────────
    await db.knowledge_base.delete_many({"user_id": user_id})
    kb_entries = [
        {"id": str(uuid.uuid4()), "user_id": user_id, "title": "Company Overview",
         "content": "We are an AI-powered email automation platform that helps businesses manage communications efficiently. Founded in 2024, serving startups to enterprises.",
         "category": "Company Information", "tags": ["company", "about"], "is_active": True, "created_at": now, "updated_at": now},
        {"id": str(uuid.uuid4()), "user_id": user_id, "title": "Product Features",
         "content": "Smart Email Classification, AI-Powered Responses, Auto-Send, Meeting Detection, Follow-Up Management, Thread Tracking, Calendar Integration, Knowledge Base, Intent Management, Analytics.",
         "category": "Product", "tags": ["features", "product"], "is_active": True, "created_at": now, "updated_at": now},
        {"id": str(uuid.uuid4()), "user_id": user_id, "title": "Meeting and Calendar Features",
         "content": "Detects meetings from emails, extracts details, creates calendar events with Google Meet links, handles rescheduling, sends reminders. Works with Google Calendar and Outlook.",
         "category": "Meetings", "tags": ["calendar", "meetings"], "is_active": True, "created_at": now, "updated_at": now},
        {"id": str(uuid.uuid4()), "user_id": user_id, "title": "Pricing Information",
         "content": "Starter $29/mo (500 emails, 1 account), Professional $99/mo (2000 emails, 3 accounts, calendar, follow-ups), Enterprise Custom (unlimited). 14-day free trial.",
         "category": "Pricing", "tags": ["pricing", "plans"], "is_active": True, "created_at": now, "updated_at": now},
        {"id": str(uuid.uuid4()), "user_id": user_id, "title": "Getting Started Guide",
         "content": "1. Connect Email (OAuth Gmail/Outlook) 2. Set Up Intents 3. Add Knowledge Base 4. Configure Persona 5. Test the System",
         "category": "Documentation", "tags": ["guide", "setup"], "is_active": True, "created_at": now, "updated_at": now},
        {"id": str(uuid.uuid4()), "user_id": user_id, "title": "Support and Contact",
         "content": "Email: support@example.com. Docs at docs.example.com. Live chat for Pro/Enterprise. Common issues: OAuth fails, emails not processing, auto-send disabled.",
         "category": "Support", "tags": ["support", "help"], "is_active": True, "created_at": now, "updated_at": now},
        {"id": str(uuid.uuid4()), "user_id": user_id, "title": "Security and Privacy",
         "content": "TLS 1.3, AES-256, OAuth tokens encrypted, SOC 2 Type II, GDPR/CCPA compliant. No marketing use of emails. Role-based access, 2FA, audit logs.",
         "category": "Security", "tags": ["security", "privacy"], "is_active": True, "created_at": now, "updated_at": now},
        {"id": str(uuid.uuid4()), "user_id": user_id, "title": "Integration and API",
         "content": "Gmail, Outlook, Google Calendar, Microsoft Calendar. CRM: Salesforce, HubSpot (Enterprise). RESTful API, Webhooks, SDKs for Python/JS/Java.",
         "category": "Integration", "tags": ["api", "integration"], "is_active": True, "created_at": now, "updated_at": now},
    ]
    res = await db.knowledge_base.insert_many(kb_entries)
    print(f"Seeded {len(res.inserted_ids)} knowledge base entries")

    # ── 4. Seed Campaign Templates ────────────────────────────────
    await db.campaign_templates.delete_many({"user_id": user_id})
    template_initial_id = str(uuid.uuid4())
    template_fu1_id = str(uuid.uuid4())
    template_fu2_id = str(uuid.uuid4())
    templates = [
        {"id": template_initial_id, "user_id": user_id,
         "name": "Cold Outreach - Initial",
         "description": "Initial cold outreach email for SaaS prospects",
         "subject": "Quick question about {{company}}'s email workflow",
         "body": "Hi {{first_name}},\n\nI noticed {{company}} is growing fast. Many teams at your stage spend hours daily managing email responses manually.\n\nWe built an AI-powered platform that automates email responses while maintaining your personal touch. Companies like yours typically see 60% time savings in the first month.\n\nWould you be open to a quick 15-minute call this week?\n\nBest,\nAmit",
         "available_tags": ["email", "first_name", "last_name", "company", "title"],
         "template_type": "initial", "times_used": 0, "is_active": True, "created_at": now, "updated_at": now},
        {"id": template_fu1_id, "user_id": user_id,
         "name": "Follow-up 1 - Value Add",
         "description": "First follow-up with value proposition",
         "subject": "Re: Quick question about {{company}}'s email workflow",
         "body": "Hi {{first_name}},\n\nJust following up on my previous email. I wanted to share a quick case study - one of our clients reduced their email response time from 4 hours to 15 minutes using our AI assistant.\n\nWould love to show you how it works. Are you free for a brief call?\n\nBest,\nAmit",
         "available_tags": ["email", "first_name", "last_name", "company"],
         "template_type": "follow_up_1", "times_used": 0, "is_active": True, "created_at": now, "updated_at": now},
        {"id": template_fu2_id, "user_id": user_id,
         "name": "Follow-up 2 - Last Touch",
         "description": "Final follow-up before closing the loop",
         "subject": "Re: Quick question about {{company}}'s email workflow",
         "body": "Hi {{first_name}},\n\nI don't want to be a pest, so this will be my last note. If email automation isn't a priority right now, no worries at all.\n\nBut if you'd like to explore how AI can save your team hours each week, I'm happy to chat anytime.\n\nAll the best,\nAmit",
         "available_tags": ["email", "first_name", "last_name", "company"],
         "template_type": "follow_up_2", "times_used": 0, "is_active": True, "created_at": now, "updated_at": now},
    ]
    res = await db.campaign_templates.insert_many(templates)
    print(f"Seeded {len(res.inserted_ids)} campaign templates")

    # ── 5. Seed Campaign Contacts ─────────────────────────────────
    await db.campaign_contacts.delete_many({"user_id": user_id})
    contact_ids = []
    contacts_data = [
        {"first_name": "Sarah", "last_name": "Johnson", "email": "sarah.johnson@techcorp.com",
         "company": "TechCorp", "title": "VP of Operations", "company_domain": "techcorp.com", "tags": ["saas", "enterprise"]},
        {"first_name": "Michael", "last_name": "Chen", "email": "michael.chen@startupai.io",
         "company": "StartupAI", "title": "CEO", "company_domain": "startupai.io", "tags": ["startup", "ai"]},
        {"first_name": "Emily", "last_name": "Williams", "email": "emily.w@growthco.com",
         "company": "GrowthCo", "title": "Head of Sales", "company_domain": "growthco.com", "tags": ["sales", "mid-market"]},
        {"first_name": "David", "last_name": "Kumar", "email": "david.kumar@finservices.com",
         "company": "FinServices", "title": "CTO", "company_domain": "finservices.com", "tags": ["fintech", "enterprise"]},
        {"first_name": "Lisa", "last_name": "Park", "email": "lisa.park@mediaglobal.com",
         "company": "MediaGlobal", "title": "Marketing Director", "company_domain": "mediaglobal.com", "tags": ["media", "marketing"]},
        {"first_name": "James", "last_name": "Wilson", "email": "james.wilson@retailhub.com",
         "company": "RetailHub", "title": "COO", "company_domain": "retailhub.com", "tags": ["retail", "ecommerce"]},
        {"first_name": "Priya", "last_name": "Sharma", "email": "priya.sharma@healthtechpro.com",
         "company": "HealthTechPro", "title": "Product Manager", "company_domain": "healthtechpro.com", "tags": ["healthtech", "saas"]},
        {"first_name": "Robert", "last_name": "Taylor", "email": "robert.t@cloudnine.io",
         "company": "CloudNine", "title": "Engineering Lead", "company_domain": "cloudnine.io", "tags": ["cloud", "devtools"]},
    ]
    contacts = []
    for c in contacts_data:
        cid = str(uuid.uuid4())
        contact_ids.append(cid)
        contacts.append({
            "id": cid, "user_id": user_id,
            "email": c["email"], "first_name": c["first_name"], "last_name": c["last_name"],
            "company": c["company"], "title": c["title"], "company_domain": c["company_domain"],
            "linkedin_url": None, "custom_fields": {}, "status": "active",
            "email_verified": False, "verification_status": None,
            "emails_sent": 0, "emails_opened": 0, "emails_replied": 0,
            "last_contacted": None, "tags": c["tags"],
            "created_at": now, "updated_at": now
        })
    res = await db.campaign_contacts.insert_many(contacts)
    print(f"Seeded {len(res.inserted_ids)} campaign contacts")

    # ── 6. Seed Contact Lists ─────────────────────────────────────
    await db.contact_lists.delete_many({"user_id": user_id})
    lists = [
        {"id": str(uuid.uuid4()), "user_id": user_id,
         "name": "Enterprise Prospects", "description": "Large enterprise contacts",
         "contact_ids": [contact_ids[0], contact_ids[3]],
         "total_contacts": 2, "created_at": now, "updated_at": now},
        {"id": str(uuid.uuid4()), "user_id": user_id,
         "name": "SaaS Founders", "description": "Startup and SaaS company founders/leaders",
         "contact_ids": [contact_ids[1], contact_ids[6], contact_ids[7]],
         "total_contacts": 3, "created_at": now, "updated_at": now},
        {"id": str(uuid.uuid4()), "user_id": user_id,
         "name": "Sales & Marketing", "description": "Sales and marketing decision makers",
         "contact_ids": [contact_ids[2], contact_ids[4], contact_ids[5]],
         "total_contacts": 3, "created_at": now, "updated_at": now},
    ]
    res = await db.contact_lists.insert_many(lists)
    print(f"Seeded {len(res.inserted_ids)} contact lists")

    # ── 7. Seed Lead Qualification Criteria ───────────────────────
    await db.lead_qualification_criteria.delete_many({"user_id": user_id})
    qual_criteria_id = str(uuid.uuid4())
    qual_criteria = [
        {
            "id": qual_criteria_id, "user_id": user_id,
            "name": "Default B2B Qualification",
            "description": "Standard B2B lead qualification using questions",
            "is_enabled": True, "criteria_type": "question_based",
            "rules": [],
            "questions": [
                {"question_text": "What is the size of your team that handles email communications?",
                 "question_key": "team_size", "expected_answer_type": "text",
                 "qualifying_answers": None, "disqualifying_answers": None, "weight": 0.8, "is_required": True, "priority": 1},
                {"question_text": "What is your current monthly email volume?",
                 "question_key": "email_volume", "expected_answer_type": "text",
                 "qualifying_answers": None, "disqualifying_answers": None, "weight": 0.7, "is_required": True, "priority": 2},
                {"question_text": "What is your budget range for email automation tools?",
                 "question_key": "budget", "expected_answer_type": "choice",
                 "qualifying_answers": ["$50-200/mo", "$200-500/mo", "$500+/mo", "Flexible"],
                 "disqualifying_answers": ["$0", "No budget"], "weight": 1.0, "is_required": False, "priority": 3},
            ],
            "min_qualification_score": 0.6, "max_exchanges": 2, "auto_disqualify_on_fail": True,
            "is_active": True, "created_at": now, "updated_at": now
        }
    ]
    res = await db.lead_qualification_criteria.insert_many(qual_criteria)
    print(f"Seeded {len(res.inserted_ids)} lead qualification criteria")

    # Update user with default criteria
    await db.users.update_one({"id": user_id}, {"$set": {
        "default_qualification_criteria_id": qual_criteria_id,
        "global_lead_qualification_enabled": True,
    }})

    # ── 8. Seed Lead Nurturing Config ─────────────────────────────
    await db.lead_nurturing_configs.delete_many({"user_id": user_id})
    nurturing_config_id = str(uuid.uuid4())
    nurturing = [
        {
            "id": nurturing_config_id, "user_id": user_id,
            "name": "Default Nurturing Flow",
            "description": "Standard nurturing for inbound leads",
            "is_enabled": True,
            "questions": [
                {"question_id": str(uuid.uuid4()), "question_text": "What challenges are you currently facing with email management?",
                 "context_keywords": ["challenge", "problem", "issue"], "priority": 1, "max_asks": 1, "is_required": False},
                {"question_id": str(uuid.uuid4()), "question_text": "How many team members handle email responses?",
                 "context_keywords": ["team", "members", "staff"], "priority": 2, "max_asks": 1, "is_required": False},
                {"question_id": str(uuid.uuid4()), "question_text": "What tools are you currently using for email automation?",
                 "context_keywords": ["tool", "software", "automation", "platform"], "priority": 3, "max_asks": 1, "is_required": False},
                {"question_id": str(uuid.uuid4()), "question_text": "Would you be interested in a personalized demo?",
                 "context_keywords": ["demo", "trial", "test", "see"], "priority": 4, "max_asks": 1, "is_required": False},
            ],
            "questions_per_email": 2, "max_exchanges": 2,
            "use_contextual_questions": True, "natural_integration": True, "avoid_interrogation": True,
            "is_active": True, "created_at": now, "updated_at": now
        }
    ]
    res = await db.lead_nurturing_configs.insert_many(nurturing)
    print(f"Seeded {len(res.inserted_ids)} lead nurturing configs")

    # Update user with default nurturing config
    await db.users.update_one({"id": user_id}, {"$set": {
        "default_nurturing_config_id": nurturing_config_id,
        "global_lead_nurturing_enabled": True,
    }})

    # ── 9. Seed Sample Inbound Leads ──────────────────────────────
    await db.inbound_leads.delete_many({"user_id": user_id})
    demo_intent = next((i for i in intents if i["name"] == "Demo Request"), None)
    pricing_intent = next((i for i in intents if i["name"] == "Pricing Request"), None)

    leads = [
        {
            "id": str(uuid.uuid4()), "user_id": user_id,
            "lead_name": "Alex Rivera", "lead_email": "alex.rivera@innovate.co",
            "company_name": "InnovateCo", "job_title": "Head of Operations",
            "company_size": "50-200", "industry": "Technology", "phone": "+1-555-0101",
            "specific_interests": "AI email automation for customer support team",
            "requirements": "Need to handle 500+ support emails daily",
            "source": "email", "stage": "qualified", "score": 85, "priority": "high",
            "stage_changed_at": now,
            "stage_history": [
                {"from": "new", "to": "contacted", "at": now, "by": "system"},
                {"from": "contacted", "to": "qualified", "at": now, "by": "system"}
            ],
            "initial_email_id": str(uuid.uuid4()), "email_ids": [str(uuid.uuid4())],
            "intent_id": demo_intent["id"] if demo_intent else None,
            "intent_name": "Demo Request",
            "emails_received": 3, "emails_sent": 2,
            "last_contact_at": now, "last_reply_at": now,
            "qualification_checked": True, "qualification_score": 85,
            "qualification_reasons": ["High email volume", "Clear budget", "Decision maker"],
            "qualification_criteria_id": qual_criteria_id, "qualification_attempt": 1,
            "nurturing_enabled": False, "nurturing_exchanges_count": 2,
            "meeting_scheduled": True,
            "meeting_date": (datetime.now(timezone.utc) + timedelta(days=3)).isoformat(),
            "activities": [
                {"timestamp": now, "activity_type": "email_received", "description": "Initial demo request received", "details": {}, "performed_by": "system"},
                {"timestamp": now, "activity_type": "email_sent", "description": "Auto-reply with demo scheduling link", "details": {}, "performed_by": "system"},
                {"timestamp": now, "activity_type": "stage_changed", "description": "Qualified after nurturing exchange", "details": {"from": "contacted", "to": "qualified"}, "performed_by": "system"},
            ],
            "is_active": True, "created_at": now, "updated_at": now
        },
        {
            "id": str(uuid.uuid4()), "user_id": user_id,
            "lead_name": "Maria Santos", "lead_email": "maria.santos@globalretail.com",
            "company_name": "GlobalRetail", "job_title": "IT Director",
            "company_size": "200-1000", "industry": "Retail", "phone": "+1-555-0202",
            "specific_interests": "Email automation for customer inquiries",
            "requirements": "Integration with existing CRM",
            "source": "email", "stage": "contacted", "score": 65, "priority": "medium",
            "stage_changed_at": now,
            "stage_history": [
                {"from": "new", "to": "contacted", "at": now, "by": "system"},
            ],
            "initial_email_id": str(uuid.uuid4()), "email_ids": [str(uuid.uuid4())],
            "intent_id": pricing_intent["id"] if pricing_intent else None,
            "intent_name": "Pricing Request",
            "emails_received": 2, "emails_sent": 1,
            "last_contact_at": now,
            "qualification_checked": False, "qualification_score": 0,
            "qualification_reasons": [],
            "nurturing_enabled": True, "nurturing_exchanges_count": 1,
            "nurturing_config_id": nurturing_config_id,
            "meeting_scheduled": False,
            "activities": [
                {"timestamp": now, "activity_type": "email_received", "description": "Pricing inquiry received", "details": {}, "performed_by": "system"},
                {"timestamp": now, "activity_type": "email_sent", "description": "Auto-reply with pricing info", "details": {}, "performed_by": "system"},
            ],
            "is_active": True, "created_at": now, "updated_at": now
        },
        {
            "id": str(uuid.uuid4()), "user_id": user_id,
            "lead_name": "Tom Baker", "lead_email": "tom.baker@edutechpro.com",
            "company_name": "EduTechPro", "job_title": "Founder",
            "company_size": "10-50", "industry": "Education Technology",
            "specific_interests": "Automated follow-ups for student inquiries",
            "source": "email", "stage": "new", "score": 40, "priority": "medium",
            "stage_changed_at": now, "stage_history": [],
            "initial_email_id": str(uuid.uuid4()), "email_ids": [str(uuid.uuid4())],
            "intent_id": demo_intent["id"] if demo_intent else None,
            "intent_name": "Demo Request",
            "emails_received": 1, "emails_sent": 0,
            "qualification_checked": False, "qualification_score": 0,
            "nurturing_enabled": True, "nurturing_exchanges_count": 0,
            "nurturing_config_id": nurturing_config_id,
            "meeting_scheduled": False,
            "activities": [
                {"timestamp": now, "activity_type": "email_received", "description": "Demo request from startup founder", "details": {}, "performed_by": "system"},
            ],
            "is_active": True, "created_at": now, "updated_at": now
        },
    ]
    res = await db.inbound_leads.insert_many(leads)
    print(f"Seeded {len(res.inserted_ids)} inbound leads")

    # ── 10. Seed a sample Campaign (draft) ────────────────────────
    await db.campaigns.delete_many({"user_id": user_id})
    campaign_id = str(uuid.uuid4())
    campaign = {
        "id": campaign_id, "user_id": user_id,
        "name": "Q1 2026 SaaS Outreach",
        "description": "Cold outreach to SaaS founders and enterprise prospects",
        "contact_ids": contact_ids[:5],
        "contact_tags": ["saas", "enterprise"],
        "list_ids": [],
        "initial_template_id": template_initial_id,
        "follow_up_config": {
            "enabled": True, "count": 2, "intervals": [3, 5],
            "template_ids": [template_fu1_id, template_fu2_id]
        },
        "tracking_settings": {
            "enable_open_tracking": True, "enable_click_tracking": True,
            "enable_reply_tracking": True, "enable_sentiment_analysis": True
        },
        "email_account_ids": [],
        "daily_limit_per_account": 50,
        "random_delay_min": 60, "random_delay_max": 300,
        "timezone": "Asia/Kolkata",
        "status": "draft",
        "total_contacts": 5, "emails_sent": 0, "emails_pending": 5, "emails_failed": 0,
        "emails_opened": 0, "emails_clicked": 0, "emails_replied": 0, "emails_bounced": 0,
        "open_rate": 0.0, "click_rate": 0.0, "reply_rate": 0.0, "bounce_rate": 0.0,
        "positive_replies": 0, "neutral_replies": 0, "negative_replies": 0,
        "leads_generated": 0, "lead_rate": 0.0,
        "opportunities_created": 0, "opportunities_rate": 0.0,
        "conversions": 0, "conversion_rate": 0.0,
        "emails_delivered": 0, "delivery_rate": 0.0, "inbox_rate": 0.0,
        "verify_emails": False,
        "created_at": now, "updated_at": now
    }
    await db.campaigns.insert_one(campaign)
    print(f"Seeded 1 campaign (draft)")

    # ── Summary ───────────────────────────────────────────────────
    print("\n=== SEED DATA SUMMARY ===")
    print(f"  User:                    {user_email} (pass: ij@123, role: admin)")
    print(f"  Intents:                 {len(intents)} (2 lead intents with qualification+nurturing)")
    print(f"  Knowledge Base:          {len(kb_entries)} entries across 8 categories")
    print(f"  Campaign Templates:      {len(templates)} (1 initial + 2 follow-ups)")
    print(f"  Campaign Contacts:       {len(contacts_data)}")
    print(f"  Contact Lists:           {len(lists)}")
    print(f"  Lead Qual. Criteria:     1 (question-based)")
    print(f"  Lead Nurturing Configs:  1 (4 contextual questions)")
    print(f"  Inbound Leads:           {len(leads)} (stages: qualified, contacted, new)")
    print(f"  Campaigns:               1 (draft, Q1 outreach)")
    print("=========================\n")

    client.close()

if __name__ == "__main__":
    asyncio.run(seed())
