"""Explicit disposable PostgreSQL/Redis configuration for integration CI."""
from .test_settings import *
import os
DATABASES = {'default': {'ENGINE': 'django.db.backends.postgresql', 'NAME': 'hos_test', 'USER': 'hos_test', 'PASSWORD': os.environ['TEST_DB_PASSWORD'], 'HOST': os.getenv('TEST_DB_HOST','127.0.0.1'), 'PORT': os.getenv('TEST_DB_PORT','5432')}}
CACHES = {'default': {'BACKEND': 'django_redis.cache.RedisCache', 'LOCATION': os.getenv('TEST_REDIS_URL','redis://127.0.0.1:6379/15')}}
