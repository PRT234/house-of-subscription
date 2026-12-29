from datetime import datetime, timedelta, timezone
import logging
import jwt
from django.conf import settings
from google.oauth2 import id_token as google_id_token
from google.auth.transport import requests

logger = logging.getLogger(__name__)

def create_access_token(user_id: str, email: str) -> str:
    payload = {
        'sub': str(user_id),
        'email': email,
        'exp': datetime.now(timezone.utc) + timedelta(hours=settings.JWT_EXPIRY_HOURS),
        'iat': datetime.now(timezone.utc),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)

def verify_google_token(id_token: str) -> dict:
    """Verify Google ID token locally using google-auth to prevent API rate limits."""
    client_id = getattr(settings, 'GOOGLE_CLIENT_ID', '').strip()
    if not client_id:
        raise ValueError('Google sign-in is not configured')
    try:
        request = requests.Request()
        id_info = google_id_token.verify_oauth2_token(
            id_token, request, client_id
        )
        if not id_info.get('email_verified') or not id_info.get('email'):
            raise ValueError('Google email must be verified')
        return {
            'email': id_info['email'],
            'name': id_info.get('name', ''),
            'picture': id_info.get('picture', ''),
        }
    except ValueError:
        raise
    except Exception as exc:
        logger.warning('Google token verification failed: %s', type(exc).__name__)
        raise ValueError('Invalid Google token') from exc
