# AI Email Assistant - PRD

## Original Problem Statement
Clone https://github.com/Amitsjoysm/MJFINALRESPONDER branch LatestBranch. Sync up with the codebase, install Redis, start all services. Seed data for user amits.joys@gmail.com (pass: ij@123). Verify shared DB connection pooling and user task concurrency for production readiness.

## Architecture
- **Frontend**: React 19 + Tailwind CSS + Radix UI (CRACO build)
- **Backend**: FastAPI + Motor (async MongoDB) + Redis
- **Database**: MongoDB (email_assistant_db) with connection pooling (50 max, 10 min)
- **Cache/Rate Limit**: Redis (rate limiting, job queues via RQ)
- **Background Workers**: Task Orchestrator with per-user fair scheduling
- **Concurrency**: AI Concurrency Manager (5 global, 2 per-user limit with retry)

## User Personas
- **Admin**: amits.joys@gmail.com - Full access, lead management, campaigns, calendar
- **Target Users**: Business teams managing high-volume email communication

## Core Requirements
- Google OAuth for Gmail + Calendar integration
- Microsoft OAuth for Outlook integration
- AI-powered email drafting via Groq LLM (llama-3.3-70b-versatile)
- Campaign management (templates, contacts, follow-ups, analytics)
- Lead qualification (question-based) and nurturing (contextual questions)
- Calendar event detection and meeting scheduling
- HubSpot CRM integration
- Redis-backed rate limiting (100 req/min/IP)

## What's Been Implemented

### Session 1 (2026-03-13): Clone & Setup
- Cloned repo from LatestBranch, synced to /app
- Created 4 missing modules: `db.py`, `orchestrator_service.py`, `ai_concurrency.py`, `redis_rate_limiter.py`
- Installed Redis server
- Updated GROQ_API_KEY, OAuth redirect URIs
- All services running: Backend, Frontend, MongoDB, Redis

### Session 2 (2026-03-13): Seed Data & Verification
- Created comprehensive seed data for user amits.joys@gmail.com:
  - 8 intents (2 lead intents with qualification+nurturing)
  - 8 knowledge base entries across 8 categories
  - 3 campaign templates (initial + 2 follow-ups)
  - 8 campaign contacts with tags
  - 3 contact lists (Enterprise, SaaS Founders, Sales & Marketing)
  - 1 lead qualification criteria (question-based, 3 questions)
  - 1 lead nurturing config (4 contextual questions)
  - 3 inbound leads (qualified, contacted, new stages)
  - 1 draft campaign (Q1 2026 SaaS Outreach)
- Verified shared DB: singleton pattern, 50-pool connection, workers share instance
- Verified concurrency: orchestrator running (7 tasks dispatched, 0 failed), AI concurrency per-user limits, retry mechanism
- Verified Redis: connected, rate limiting works (allows within limit, blocks excess)
- All API endpoints tested and working (100% pass rate)

## Google OAuth Redirect URI
`https://services-integration.preview.emergentagent.com/api/oauth/google/callback`

## Verification Results
- 33/34 local tests passed (1 expected: orchestrator runs only in server process)
- 9/9 backend API endpoints pass
- Frontend login + dashboard working

## Prioritized Backlog
- P0: Add redirect URI in Google Cloud Console and test OAuth flow
- P1: Connect email account and test end-to-end email processing
- P2: Run a test campaign with seeded contacts
- P3: Configure HubSpot integration
- P3: Install psutil for system resource monitoring in health checks
