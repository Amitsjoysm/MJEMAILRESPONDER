# AI Email Assistant - PRD

## Original Problem Statement
Clone https://github.com/Amitsjoysm/MJFINALRESPONDER branch LatestBranch. Sync up with the codebase and restart complete app by installing Redis and starting all services to ensure complete scalable app loads correctly. Provide Google OAuth redirect URL.

## Architecture
- **Frontend**: React 19 + Tailwind CSS + Radix UI (CRACO build)
- **Backend**: FastAPI + Motor (async MongoDB) + Redis
- **Database**: MongoDB (email_assistant_db)
- **Queue**: Redis (rate limiting, job queues via RQ)
- **Background Workers**: Task Orchestrator with email polling, follow-up checking, campaign processing

## Core Requirements
- Google OAuth for Gmail + Calendar integration
- Microsoft OAuth for Outlook integration
- AI-powered email drafting (Groq LLM)
- Campaign management with contacts, templates, analytics
- Lead qualification and nurturing
- Calendar event detection and management
- HubSpot CRM integration

## What's Been Implemented (2026-03-13)
- Cloned repo from LatestBranch and synced to /app
- Created 4 missing modules: `db.py`, `orchestrator_service.py`, `ai_concurrency.py`, `redis_rate_limiter.py`
- Installed Redis server and started it
- Updated GROQ_API_KEY with user-provided key
- Updated OAuth redirect URIs to match current preview URL
- All services running: Backend (FastAPI), Frontend (React), MongoDB, Redis
- Task Orchestrator running with email/campaign workers

## Google OAuth Redirect URI
`https://services-integration.preview.emergentagent.com/api/oauth/google/callback`

## Prioritized Backlog
- P0: Verify end-to-end OAuth flow works with Google Console configuration
- P1: Seed test data for demo/testing
- P2: Production deployment configuration
- P3: Microsoft OAuth verification

## Next Tasks
- User to add redirect URI in Google Cloud Console
- Test full OAuth flow for email account linking
- Configure production environment variables
