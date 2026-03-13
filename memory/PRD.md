# AI Email Assistant - PRD

## Original Problem Statement
Clone https://github.com/Amitsjoysm/MJFINALRESPONDER branch LatestBranch. Sync up with the codebase, install Redis, start all services. Seed data for user amits.joys@gmail.com (pass: ij@123). Verify shared DB connection pooling and user task concurrency. Add OTP-based email verification on registration - only verified users can login.

## Architecture
- **Frontend**: React 19 + Tailwind CSS + Radix UI (CRACO build)
- **Backend**: FastAPI + Motor (async MongoDB) + Redis
- **Database**: MongoDB (email_assistant_db) with connection pooling (50 max, 10 min)
- **Cache/Rate Limit**: Redis (rate limiting, job queues)
- **Background Workers**: Task Orchestrator with per-user fair scheduling
- **Email (SMTP)**: Gmail SMTP (ramshinde789553@gmail.com) for OTP delivery

## What's Been Implemented

### Session 1 (2026-03-13): Clone & Setup
- Cloned repo, created missing modules, installed Redis, updated Groq API key and OAuth URIs

### Session 2 (2026-03-13): Seed Data & Scalability Verification
- Comprehensive seed data for all models
- Verified shared DB connection pooling and concurrency

### Session 3 (2026-03-13): OTP Email Verification
- Created `services/otp_service.py` - 6-digit OTP with 10min expiry, max 5 attempts, Gmail SMTP delivery
- Modified `routes/auth_routes.py`:
  - POST /auth/register -> no longer returns token; sends OTP, returns `{requires_verification: true}`
  - POST /auth/verify-otp -> validates OTP, marks user verified, returns token
  - POST /auth/resend-otp -> resends new OTP
  - POST /auth/login -> blocks unverified users (403), auto-sends new OTP
- Updated `models/user.py` -> added `email_verified` field, `OTPRequest`, `ResendOTPRequest`
- Updated `frontend/src/pages/AuthPage.js` -> OTP input screen with 6-digit boxes, resend cooldown, back button
- Updated `frontend/src/context/AuthContext.js` -> `verifyOtp`, `resendOtp` methods
- Updated `frontend/src/api.js` -> `verifyOtp`, `resendOtp` API calls
- Added SMTP_EMAIL and SMTP_PASSWORD to backend .env
- Marked amits.joys@gmail.com as email_verified=true
- All existing features unaffected (100% regression pass)

## Google OAuth Redirect URI
`https://services-integration.preview.emergentagent.com/api/oauth/google/callback`

## Prioritized Backlog
- P0: Add redirect URI in Google Cloud Console
- P1: Rate limiting on OTP endpoints
- P2: Campaign execution testing
- P3: HubSpot integration setup
