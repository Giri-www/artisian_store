# ============================================================
# Stage 1: Build Tailwind CSS
# ============================================================
FROM node:20-alpine AS assets

WORKDIR /app

COPY package.json tailwind.config.js ./
RUN npm install --frozen-lockfile

COPY templates ./templates
COPY static ./static

RUN npx tailwindcss -i ./static/css/input.css -o ./static/css/main.css --minify

# ============================================================
# Stage 2: Python runtime
# ============================================================
FROM python:3.12-slim AS runtime

# Prevent Python from writing .pyc files and buffering stdout
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

WORKDIR /app

# System dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev \
    gcc \
    curl \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements/production.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r production.txt

# Copy application code
COPY . .

# Copy compiled CSS from assets stage
COPY --from=assets /app/static/css/main.css ./static/css/main.css

# Collect static files (SECRET_KEY is dummy build-only value)
RUN SECRET_KEY=dummy-build-key-not-used-at-runtime \
    DATABASE_URL=sqlite:///dummy.db \
    DJANGO_SETTINGS_MODULE=config.settings.production \
    ALLOWED_HOSTS=localhost \
    python manage.py collectstatic --noinput --clear

# Create non-root user
RUN addgroup --system artisan && adduser --system --group artisan
RUN chown -R artisan:artisan /app
USER artisan

EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8000/health/ || exit 1

CMD ["gunicorn", "config.wsgi:application", \
     "--bind", "0.0.0.0:8000", \
     "--workers", "4", \
     "--worker-class", "gthread", \
     "--threads", "2", \
     "--timeout", "60", \
     "--keep-alive", "5", \
     "--max-requests", "1000", \
     "--max-requests-jitter", "100", \
     "--access-logfile", "-", \
     "--error-logfile", "-"]
