"""
Development settings.
"""
from .base import *  # noqa
from .base import env, BASE_DIR

DEBUG = True
SECRET_KEY = env('SECRET_KEY', default='django-insecure-dev-key-change-in-production-123456789')
ALLOWED_HOSTS = ['*']

# Development database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': env('POSTGRES_DB', default='artisan_store_dev'),
        'USER': env('POSTGRES_USER', default='postgres'),
        'PASSWORD': env('POSTGRES_PASSWORD', default='postgres'),
        'HOST': env('POSTGRES_HOST', default='localhost'),
        'PORT': env('POSTGRES_PORT', default='5432'),
        'CONN_MAX_AGE': 0,
    }
}

# Development cache (local memory for simplicity, Redis if available)
REDIS_URL = env('REDIS_URL', default='redis://localhost:6379/0')

try:
    import django_redis  # noqa
    CACHES = {
        'default': {
            'BACKEND': 'django_redis.cache.RedisCache',
            'LOCATION': REDIS_URL,
            'OPTIONS': {
                'CLIENT_CLASS': 'django_redis.client.DefaultClient',
            },
            'TIMEOUT': 300,
        }
    }
    SESSION_ENGINE = 'django.contrib.sessions.backends.cache'
    SESSION_CACHE_ALIAS = 'default'
    CELERY_BROKER_URL = REDIS_URL
except ImportError:
    CACHES = {'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}}
    CELERY_BROKER_URL = REDIS_URL

# Email: print to console in development
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# Static files
STATICFILES_STORAGE = 'django.contrib.staticfiles.storage.StaticFilesStorage'

# Media files: local storage in dev
DEFAULT_FILE_STORAGE = 'django.core.files.storage.FileSystemStorage'

# Debug toolbar
INSTALLED_APPS += ['debug_toolbar']  # noqa
MIDDLEWARE += ['debug_toolbar.middleware.DebugToolbarMiddleware']  # noqa
INTERNAL_IPS = ['127.0.0.1']

# Logging
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },
    'loggers': {
        'django.db.backends': {
            'handlers': ['console'],
            'level': 'DEBUG' if env.bool('LOG_SQL', default=False) else 'WARNING',
            'propagate': False,
        },
    },
}

# CORS
CORS_ALLOW_ALL_ORIGINS = True

# Less strict security in dev
AXES_FAILURE_LIMIT = 100
