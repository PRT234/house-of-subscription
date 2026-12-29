"""Run a disposable browser-test backend; never load developer settings."""
import os
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
os.environ['DJANGO_SETTINGS_MODULE'] = 'hos_project.test_settings'
from django.conf import settings
with tempfile.TemporaryDirectory(prefix='hos-e2e-') as directory:
    settings.DATABASES['default']['NAME'] = str(Path(directory) / 'test.sqlite3')
    settings.ALLOWED_HOSTS = ['127.0.0.1', 'localhost']
    settings.MIDDLEWARE = ['corsheaders.middleware.CorsMiddleware']
    settings.CORS_ALLOWED_ORIGINS = ['http://127.0.0.1:3100', 'http://localhost:3100']
    import django
    django.setup()
    from django.core.management import call_command
    call_command('migrate', interactive=False, skip_checks=True, verbosity=0)
    call_command('runserver', '127.0.0.1:8100', use_reloader=False, skip_checks=True)
