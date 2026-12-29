import pytest
from subscriptions.models import Subscription, SubscriptionEvent

PAYLOAD = dict(name='Test subscription',amount='100.00',currency='INR',billing_frequency='monthly',next_renewal_date='2030-01-01',category='software',status='active')

def create(client):
    response = client.post('/api/subscriptions/', PAYLOAD, content_type='application/json')
    assert response.status_code == 200, response.content
    return response.json()['id']

@pytest.mark.django_db
def test_lifecycle_and_price_history(authenticated):
    client, user = authenticated
    key = create(client)
    assert client.get(f'/api/subscriptions/{key}').status_code == 200
    response = client.put(f'/api/subscriptions/{key}', {'amount':'150.00'}, content_type='application/json')
    assert response.status_code == 200, response.content
    assert SubscriptionEvent.objects.filter(subscription_id=key,event_type='price_changed').count() == 1
    assert client.delete(f'/api/subscriptions/{key}').status_code == 200
    assert Subscription.objects.get(pk=key).status == 'cancelled'

@pytest.mark.django_db
def test_sharing_limits_and_cache_invalidation(authenticated):
    client, _ = authenticated
    key = create(client)
    assert client.get('/api/subscriptions/summary').json()['monthly_total'] == 100
    path = f'/api/subscriptions/{key}/shares'
    response = client.post(path, {'shared_with_name':'Friend','share_amount':'40'}, content_type='application/json')
    assert response.status_code == 200, response.content
    share = response.json()['id']
    assert client.get('/api/subscriptions/summary').json()['monthly_total'] == 60
    assert client.post(path, {'shared_with_name':'Other','share_amount':'70'}, content_type='application/json').status_code == 400
    assert client.delete(f'{path}/{share}').status_code == 200
    assert client.get('/api/subscriptions/summary').json()['monthly_total'] == 100

@pytest.mark.django_db
@pytest.mark.parametrize('patch', [{'amount':-1},{'billing_frequency':'invalid'},{'status':'invalid'}])
def test_invalid_subscription_rejected(authenticated, patch):
    client, _ = authenticated
    response = client.post('/api/subscriptions/', PAYLOAD | patch, content_type='application/json')
    assert response.status_code == 422

@pytest.mark.django_db
def test_exports_and_account_deletion(authenticated):
    client, user = authenticated
    create(client)
    response = client.get('/api/import/export-csv')
    assert response.status_code == 200
    assert b'Test subscription' in response.content
    response = client.get('/api/import/export-pdf')
    assert response.status_code == 200, response.content
    assert response.content.startswith(b'%PDF')
    assert client.delete('/api/auth/delete-account').status_code == 200
    assert not Subscription.objects.filter(user_id=user.pk).exists()
    assert client.get('/api/auth/me').status_code == 401

@pytest.mark.django_db
@pytest.mark.parametrize('path',['/api/email/accounts','/api/plaid/connections'])
def test_disabled_integrations(authenticated,path):
    client, _ = authenticated
    assert client.get(path).status_code == 403
