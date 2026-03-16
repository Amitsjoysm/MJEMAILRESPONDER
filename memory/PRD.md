# AI Email Assistant (AutoSDR) - PRD

## Original Problem Statement
Clone MJFINALRESPONDER LatestBranch, setup all services, seed data, add OTP verification, enhance test-email sandbox, add Replay & Compare, fix calendar rescheduling, create production build artifact for apps.autosdr.ai.

## Architecture
- **Frontend**: React 19 + Tailwind CSS + Radix UI (CRACO) -> static build served by Nginx
- **Backend**: FastAPI + Motor (async MongoDB) + Redis -> 4 Uvicorn workers behind Nginx reverse proxy
- **Database**: MongoDB (email_assistant_db) with 50-pool connections
- **AI**: Groq LLM (llama-3.3-70b-versatile) with retry + rate limit handling
- **Email**: Gmail SMTP for OTP verification
- **Background**: Task Orchestrator with email/campaign workers
- **Production**: Single server: Nginx (static + reverse proxy) -> FastAPI + MongoDB + Redis

## What's Been Implemented

### Session 1-2: Clone, Setup, Seed Data (2026-03-13)
- Cloned repo, created missing modules, installed Redis, seeded all data

### Session 3: OTP Email Verification (2026-03-13)
- 6-digit OTP, verified-only login, frontend OTP screen

### Session 4: Enhanced Email Sandbox (2026-03-13)
- 8 scenarios, pipeline, chat conversation, reply suggestions, lead qualification

### Session 5: Replay & Compare (2026-03-16)
- Side-by-side variant comparison with persona/KB/intent overrides

### Session 6: Calendar Rescheduling Fix + Production Build (2026-03-16)
**Calendar Fix:**
- Enhanced meeting detection prompt with reschedule detection (is_reschedule, original_reference)
- Added `delete_event_google()`, `delete_event_outlook()` methods to CalendarService
- Added `delete_old_events_for_reschedule()` - finds events by thread_id/attendees, cancels from provider and DB
- Email worker now checks is_reschedule flag before creating events, deletes old events first
- Test-session sandbox marks old events as cancelled on reschedule

**Production Build** (`/app/autosdr-production.tar.gz` - 1.2MB):
- `deploy.sh` - One-click server deployment script
- `Dockerfile` + `docker-compose.yml` - Container deployment option
- `nginx/autosdr.conf` - Nginx config with SSL, gzip, security headers, static caching
- `nginx/autosdr-docker.conf` - Docker Nginx config
- `scripts/autosdr.service` - systemd service (4 Uvicorn workers)
- `scripts/supervisor-*.conf` - Supervisor alternatives
- `scripts/start.sh` - Docker entrypoint
- `backend/` - Full backend source + .env.production template
- `frontend/build/` - Pre-built React static files
- `README.md` - Complete deployment guide

## Google OAuth Redirect URIs
- Preview: `https://services-integration.preview.emergentagent.com/api/oauth/google/callback`
- Production: `https://apps.autosdr.ai/api/oauth/google/callback`

## Testing Results (All Sessions)
- Session 1: 100% | Session 2: 100% | Session 3: 98% | Session 4: 94% | Session 5: 100% | Session 6: 100% backend, production build verified

## Prioritized Backlog
- P0: Upgrade Groq API to Dev Tier (free 100K TPD limit)
- P0: Add Google/Microsoft redirect URIs in consoles
- P1: SSL cert setup on apps.autosdr.ai
- P2: Production monitoring (health checks, alerts)
- P3: CDN for static assets
