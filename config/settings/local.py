"""
Local SQLite development settings.
Usage: DJANGO_SETTINGS_MODULE=config.settings.local
"""
from .development import *  # noqa
from .development import BASE_DIR

# SQLite - no PostgreSQL needed
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# Remove postgres-specific contrib app (not compatible with SQLite)
INSTALLED_APPS = [app for app in INSTALLED_APPS if app != 'django.contrib.postgres']  # noqa: F405

# Use local memory cache - no Redis needed
CACHES = {'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}}
SESSION_ENGINE = 'django.contrib.sessions.backends.db'

# django-ratelimit requires a shared atomic cache such as Redis. The local
# settings profile intentionally avoids Redis, so disable enforcement here and
# silence the package's cache system check for management commands.
RATELIMIT_ENABLE = False
SILENCED_SYSTEM_CHECKS = [
    *globals().get('SILENCED_SYSTEM_CHECKS', []),
    'django_ratelimit.E003',
    'django_ratelimit.W001',
]

# Celery: run tasks synchronously in-process - no broker/worker needed
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_BROKER_URL = 'memory://'
