FROM python:3.11-slim

# System deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    nginx redis-server supervisor curl && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /opt/autosdr

# Backend
COPY backend/ ./backend/
RUN pip install --no-cache-dir -r ./backend/requirements.txt

# Frontend (pre-built)
COPY frontend/build/ ./frontend/build/

# Nginx config
COPY nginx/autosdr-docker.conf /etc/nginx/sites-available/default

# Supervisor config for container
COPY scripts/supervisor-docker.conf /etc/supervisor/conf.d/autosdr.conf

# Startup script
COPY scripts/start.sh /opt/autosdr/start.sh
RUN chmod +x /opt/autosdr/start.sh

EXPOSE 80

CMD ["/opt/autosdr/start.sh"]
