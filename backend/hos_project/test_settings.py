from pathlib import Path
from cryptography.fernet import Fernet
BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = 'isolated-test-only'
DEBUG = False
TESTING = True
RATE_LIMIT_ENABLED = False
ALLOWED_HOSTS = ['testserver', 'localhost']
INSTALLED_APPS = ['django.contrib.auth','django.contrib.contenttypes','django.contrib.sessions','django.contrib.messages','django.contrib.admin','accounts','subscriptions']
MIDDLEWARE = []
ROOT_URLCONF = 'hos_project.urls'
AUTH_USER_MODEL = 'accounts.User'
DATABASES = {'default': {'ENGINE':'django.db.backends.sqlite3','NAME':':memory:'}}
CACHES = {'default': {'BACKEND':'django.core.cache.backends.locmem.LocMemCache'}}
PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
USE_TZ = True
JWT_SECRET = 'isolated-test-secret-at-least-32-characters'
JWT_ALGORITHM = 'HS256'
JWT_EXPIRY_HOURS = 24
CRON_SECRET_KEY = 'test-only'
ENCRYPTION_KEY = Fernet.generate_key().decode()
FEATURE_EMAIL_SCAN = FEATURE_BANK_LINK = False
GEMINI_API_KEY = RESEND_API_KEY = GOOGLE_CLIENT_ID = GOOGLE_CLIENT_SECRET = ''
PLAID_CLIENT_ID = PLAID_SECRET = VAPID_PUBLIC_KEY = VAPID_PRIVATE_KEY = ''
PLAID_ENV = 'sandbox'
FRONTEND_URL = 'http://localhost:3000'
