#!/usr/bin/env bash
# ============================================================================
# AutoSDR Production Deployment Script
# Host: apps.autosdr.ai
# Architecture: Nginx (frontend static + backend reverse proxy) on same server
# ============================================================================
set -euo pipefail

APP_DIR="/opt/autosdr"
FRONTEND_DIR="$APP_DIR/frontend"
BACKEND_DIR="$APP_DIR/backend"
VENV_DIR="$APP_DIR/venv"
LOG_DIR="/var/log/autosdr"

echo "============================================"
echo "  AutoSDR - Production Deployment"
echo "  Target: apps.autosdr.ai"
echo "============================================"

# ── 1. System Dependencies ─────────────────────────────────────
echo ""
echo "[1/8] Installing system dependencies..."
sudo apt-get update -qq
sudo apt-get install -y -qq \
    python3 python3-venv python3-pip \
    nginx redis-server \
    supervisor certbot python3-certbot-nginx

# ── 2. Create app user and directories ─────────────────────────
echo "[2/8] Creating app user and directories..."
if ! id -u autosdr &>/dev/null; then
    sudo useradd -r -m -s /bin/bash autosdr
fi
sudo mkdir -p "$APP_DIR" "$FRONTEND_DIR" "$BACKEND_DIR" "$LOG_DIR"
sudo chown -R autosdr:autosdr "$APP_DIR" "$LOG_DIR"

# ── 3. Deploy Backend ──────────────────────────────────────────
echo "[3/8] Deploying backend..."
# Copy backend source (excluding __pycache__, .pyc, seed scripts, test scripts)
rsync -av --delete \
    --exclude='__pycache__' --exclude='*.pyc' --exclude='.env' \
    --exclude='seed_all_data.py' --exclude='verify_scalability.py' \
    --exclude='create_seed_data.py' \
    ./backend/ "$BACKEND_DIR/"

# Setup virtualenv
if [ ! -d "$VENV_DIR" ]; then
    python3 -m venv "$VENV_DIR"
fi
"$VENV_DIR/bin/pip" install --upgrade pip
"$VENV_DIR/bin/pip" install -r "$BACKEND_DIR/requirements.txt"

# Copy production .env
cp ./backend/.env.production "$BACKEND_DIR/.env"
echo "  >> IMPORTANT: Edit $BACKEND_DIR/.env with production secrets!"

# ── 4. Deploy Frontend ─────────────────────────────────────────
echo "[4/8] Deploying frontend..."
# Copy pre-built React app
rsync -av --delete ./frontend/build/ "$FRONTEND_DIR/build/"

# ── 5. Configure Nginx ─────────────────────────────────────────
echo "[5/8] Configuring Nginx..."
sudo cp ./nginx/autosdr.conf /etc/nginx/sites-available/autosdr
sudo ln -sf /etc/nginx/sites-available/autosdr /etc/nginx/sites-enabled/autosdr
sudo rm -f /etc/nginx/sites-enabled/default

# Test nginx config
sudo nginx -t

# ── 6. SSL Certificate ─────────────────────────────────────────
echo "[6/8] SSL Certificate..."
echo "  >> If first time, run: sudo certbot --nginx -d apps.autosdr.ai"
echo "  >> Or place your certs at /etc/nginx/ssl/fullchain.pem and privkey.pem"
echo "  >> Update paths in /etc/nginx/sites-available/autosdr if needed"

# ── 7. Configure Services ──────────────────────────────────────
echo "[7/8] Configuring services..."

# Option A: systemd (preferred)
sudo cp ./scripts/autosdr.service /etc/systemd/system/autosdr.service
sudo systemctl daemon-reload
sudo systemctl enable autosdr

# Option B: supervisor (alternative - uncomment if preferred)
# sudo cp ./scripts/supervisor-autosdr.conf /etc/supervisor/conf.d/autosdr.conf
# sudo supervisorctl reread && sudo supervisorctl update

# ── 8. Start Services ──────────────────────────────────────────
echo "[8/8] Starting services..."
sudo systemctl enable redis-server
sudo systemctl start redis-server

# Start backend
sudo systemctl restart autosdr

# Restart nginx
sudo systemctl restart nginx

# ── Verify ──────────────────────────────────────────────────────
echo ""
echo "============================================"
echo "  Deployment Complete!"
echo "============================================"
echo ""
echo "  Frontend:  https://apps.autosdr.ai"
echo "  Backend:   https://apps.autosdr.ai/api/"
echo "  Health:    https://apps.autosdr.ai/api/health"
echo ""
echo "  REQUIRED POST-DEPLOYMENT STEPS:"
echo "  1. Edit $BACKEND_DIR/.env with production secrets:"
echo "     - JWT_SECRET (openssl rand -hex 64)"
echo "     - GROQ_API_KEY"
echo "     - ENCRYPTION_KEY"
echo "  2. Setup SSL: sudo certbot --nginx -d apps.autosdr.ai"
echo "  3. Update Google Console redirect URI:"
echo "     https://apps.autosdr.ai/api/oauth/google/callback"
echo "  4. Update Microsoft redirect URI:"
echo "     https://apps.autosdr.ai/api/oauth/microsoft/callback"
echo "  5. Run seed data if fresh install:"
echo "     cd $BACKEND_DIR && $VENV_DIR/bin/python seed_all_data.py"
echo ""
echo "  LOGS:"
echo "    Backend: journalctl -u autosdr -f"
echo "    Nginx:   tail -f /var/log/nginx/error.log"
echo ""
echo "  SERVICE MANAGEMENT:"
echo "    sudo systemctl start|stop|restart|status autosdr"
echo "    sudo systemctl restart nginx"
echo "============================================"
