from ninja.security import HttpBearer
import jwt
from jwt import InvalidTokenError
from django.conf import settings
from django.core.exceptions import ValidationError
from accounts.models import User

class JWTAuth(HttpBearer):
    def authenticate(self, request, token):
        try:
            payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
            user_id = payload.get('sub')
            if not user_id:
                return None
            user = User.objects.get(id=user_id, is_active=True)
            return user
        except (InvalidTokenError, User.DoesNotExist, ValueError, ValidationError, TypeError):
            return None
