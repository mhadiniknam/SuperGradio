# syntax=docker/dockerfile:1

FROM node:20-slim AS frontend_builder
WORKDIR /app/frontend
COPY frontend/package*.json ./
# Prefer reproducible installs; if lock is out of sync, fall back to install
RUN npm ci --no-audit --fund=false || npm install --no-audit --fund=false
COPY frontend/ .
RUN npm run build

FROM python:3.11-slim AS backend
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# System deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
 && rm -rf /var/lib/apt/lists/*

# Copy backend
COPY backend /app/backend

# Copy frontend build artifacts
COPY --from=frontend_builder /app/frontend/build /app/frontend/build

WORKDIR /app/backend

# Install Python deps
RUN pip install --no-cache-dir --upgrade pip \
 && pip install --no-cache-dir -r requirements.txt

# Collect static
ENV DJANGO_SETTINGS_MODULE=core.settings
RUN mkdir -p /data/media /data/uploads && chmod -R 777 /data && python manage.py collectstatic --noinput

# Runtime env
ENV DJANGO_DEBUG=False \
    DJANGO_ALLOWED_HOSTS=.hf.space,localhost,127.0.0.1 \
    DJANGO_CSRF_TRUSTED_ORIGINS=https://*.hf.space \
    DJANGO_CORS_ALLOWED_ORIGINS= \
    DJANGO_DB_PATH=/data/db.sqlite3 \
    DJANGO_MEDIA_ROOT=/data/media \
    DJANGO_UPLOADS_ROOT=/data/uploads \
    DISABLE_JOB_SESSION_CHECK=1 \
    PORT=7860

EXPOSE 7860

# Run DB migrations at container start, then start gunicorn
CMD ["sh", "-c", "python manage.py migrate --noinput && gunicorn core.wsgi:application --bind 0.0.0.0:${PORT} --workers 1 --threads 4 --timeout 120"]


