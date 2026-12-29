import pytest
from accounts.models import User
from accounts.services import create_access_token

@pytest.mark.django_db
def test_subscriptions_require_authentication(client):
    assert client.get('/api/subscriptions/').status_code == 401

@pytest.mark.django_db
def test_user_cannot_read_another_users_subscription(client):
    from subscriptions.models import Subscription
    from datetime import date
    owner = User.objects.create(username='owner', email='owner@example.test')
    visitor = User.objects.create(username='visitor', email='visitor@example.test')
    Subscription.objects.create(user=owner, name='Private', amount=10, currency='USD', billing_frequency='monthly', next_renewal_date=date(2030,1,1), category='software', status='active')
    token = create_access_token(str(visitor.id), visitor.email)
    response = client.get('/api/subscriptions/', HTTP_AUTHORIZATION=f'Bearer {token}')
    assert response.status_code == 200
    assert response.json() == []

def test_daily_jobs_reject_invalid_secret(client):
    response = client.post('/api/jobs/run-daily', HTTP_AUTHORIZATION='Bearer incorrect')
    assert response.status_code == 401
