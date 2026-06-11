"""
Testing settings.
"""
from .base import *  # noqa
from .base import BASE_DIR

DEBUG = False
SECRET_KEY = 'test-secret-key-not-for-production'
ALLOWED_HOSTS = ['*']

# Use fast password hasher in tests
PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']

# SQLite for speed (or Postgres for full FTS tests)
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'artisan_store_test',
        'USER': 'postgres',
        'PASSWORD': 'testpass',
        'HOST': 'localhost',
        'PORT': '5432',
        'TEST': {
            'NAME': 'test_artisan_store',
        },
    }
}

# In-memory cache
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
    }
}

CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True

# Email
EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'

# Media
DEFAULT_FILE_STORAGE = 'django.core.files.storage.FileSystemStorage'
MEDIA_ROOT = BASE_DIR / 'test_media'

# Disable axes in tests
AXES_ENABLED = False

# Static files
STATICFILES_STORAGE = 'django.contrib.staticfiles.storage.StaticFilesStorage'

# Faster migrations
class DisableMigrations:
    def __contains__(self, item):
        return True
    def __getitem__(self, item):
        return None

# Uncomment to skip migrations entirely (use only if all models are tested via factories):
# MIGRATION_MODULES = DisableMigrations()
