import pytest
from django.core.cache import cache
from accounts.models import User
from accounts.services import create_access_token
from subscriptions.models import UserSettings

@pytest.fixture(autouse=True)
def isolate_cache():
    cache.clear()
    yield
    cache.clear()

@pytest.fixture
def authenticated(db, client):
    user = User.objects.create_user(username='tests@example.test', email='tests@example.test', password='StrongTestPassword1!')
    UserSettings.objects.create(user=user, currency='INR')
    token = create_access_token(str(user.id), user.email)
    client.defaults['HTTP_AUTHORIZATION'] = f'Bearer {token}'
    return client, user
