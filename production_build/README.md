# AutoSDR - AI Email Assistant
## Production Deployment Guide for apps.autosdr.ai

---

## Architecture

```
Internet
   |
   v
 Nginx (port 80/443)
   |
   ├── /api/*  ──> FastAPI backend (port 8001, 4 workers)
   │                  ├── MongoDB (port 27017)
   │                  └── Redis (port 6379)
   │
   └── /*  ──> React static build (served from /opt/autosdr/frontend/build)
```

## Deployment Options

### Option A: Direct Server Deploy (Recommended)

```bash
# 1. Upload the tarball to your server
scp autosdr-production.tar.gz user@apps.autosdr.ai:~/

# 2. SSH into server
ssh user@apps.autosdr.ai

# 3. Extract
tar xzf autosdr-production.tar.gz
cd production_build

# 4. Run deploy script
chmod +x deploy.sh
sudo ./deploy.sh

# 5. Edit production secrets
sudo nano /opt/autosdr/backend/.env
#  - Set JWT_SECRET (openssl rand -hex 64)
#  - Set GROQ_API_KEY
#  - Set ENCRYPTION_KEY

# 6. Setup SSL
sudo certbot --nginx -d apps.autosdr.ai

# 7. Restart
sudo systemctl restart autosdr
sudo systemctl restart nginx
```

### Option B: Docker Compose

```bash
# 1. Extract tarball
tar xzf autosdr-production.tar.gz
cd production_build

# 2. Configure env
cp backend/.env.production backend/.env.production.local
nano backend/.env.production.local  # Edit secrets

# 3. Add SSL certs
mkdir -p nginx/ssl
cp /path/to/fullchain.pem nginx/ssl/
cp /path/to/privkey.pem nginx/ssl/

# 4. Build and run
docker-compose up -d --build

# 5. Seed data (first time only)
docker-compose exec autosdr python /opt/autosdr/backend/seed_all_data.py
```

---

## Post-Deployment Checklist

- [ ] Edit `/opt/autosdr/backend/.env` with production secrets
- [ ] Setup SSL certificate for apps.autosdr.ai
- [ ] Add Google OAuth redirect URI in Google Console:
      `https://apps.autosdr.ai/api/oauth/google/callback`
- [ ] Add Microsoft OAuth redirect URI:
      `https://apps.autosdr.ai/api/oauth/microsoft/callback`
- [ ] Run seed data if fresh install
- [ ] Verify: `curl https://apps.autosdr.ai/api/health`
- [ ] Upgrade Groq API tier for production workloads (free tier: 100K TPD)

## File Structure

```
production_build/
├── deploy.sh                         # One-click deployment script
├── Dockerfile                        # Docker build (Option B)
├── docker-compose.yml                # Docker Compose (Option B)
├── README.md                         # This file
├── backend/
│   ├── .env.production               # Production env template
│   ├── server.py                     # FastAPI main app
│   ├── config.py                     # Configuration
│   ├── db.py                         # Shared MongoDB connection pool
│   ├── requirements.txt              # Python dependencies
│   ├── seed_all_data.py              # Seed data script
│   ├── models/                       # Pydantic models
│   ├── routes/                       # API routes
│   ├── services/                     # Business logic
│   ├── workers/                      # Background workers
│   ├── middleware/                    # Security, error handling
│   ├── repositories/                 # Data access layer
│   ├── utils/                        # Utilities
│   └── scripts/                      # Admin scripts
├── frontend/
│   ├── .env.production               # Frontend env
│   └── build/                        # Pre-built React static files
├── nginx/
│   ├── autosdr.conf                  # Nginx config (direct deploy)
│   └── autosdr-docker.conf           # Nginx config (Docker)
└── scripts/
    ├── autosdr.service               # systemd service file
    ├── supervisor-autosdr.conf       # Supervisor config (alternative)
    ├── supervisor-docker.conf        # Supervisor for Docker
    └── start.sh                      # Docker entrypoint
```

## Service Management

```bash
# Backend
sudo systemctl start|stop|restart|status autosdr

# Nginx
sudo systemctl restart nginx

# Redis
sudo systemctl restart redis-server

# Logs
journalctl -u autosdr -f              # Backend logs
tail -f /var/log/nginx/error.log       # Nginx logs
```

## API Endpoints

| Endpoint | Description |
|---|---|
| `GET /api/health` | Health check |
| `GET /api/health/workers` | Worker + Redis status |
| `POST /api/auth/register` | Register (sends OTP) |
| `POST /api/auth/verify-otp` | Verify email OTP |
| `POST /api/auth/login` | Login (verified users only) |
| `GET /api/intents` | User intents |
| `GET /api/knowledge-base` | Knowledge base entries |
| `POST /api/test-session/send-message` | Email sandbox |
| `GET /api/test-session/scenarios` | Test scenarios |
| `POST /api/test-session/replay` | Replay & Compare |
| `GET /api/test-session/compare-options` | Compare config options |

## Default User

```
Email: amits.joys@gmail.com
Password: ij@123
Role: admin (email verified)
```
