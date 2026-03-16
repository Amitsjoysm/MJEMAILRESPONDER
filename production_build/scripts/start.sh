#!/bin/bash
set -e

echo "Starting AutoSDR Production..."

# Start Redis
redis-server --daemonize yes
echo "Redis started"

# Start Nginx
nginx
echo "Nginx started"

# Start Backend (foreground - so container stays alive)
cd /opt/autosdr/backend
exec uvicorn server:app --host 0.0.0.0 --port 8001 --workers 4 --log-level info
