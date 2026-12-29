from datetime import date, timedelta
from decimal import Decimal
import json
from types import SimpleNamespace
import pytest
from django.test import override_settings
from django.utils import timezone

from accounts.models import User
from subscriptions.models import KnownService, Subscription, SubscriptionEvent, SubscriptionShare, UserSettings


def _sub_payload(**overrides):
    base = {
        'name': 'Test Service',
        'amount': '199.00',
        'currency': 'INR',
        'billing_frequency': 'monthly',
        'next_renewal_date': str(date.today() + timedelta(days=10)),
        'category': 'software',
        'status': 'active',
        'is_trial': False,
        'trial_end_date': None,
    }
    base.update(overrides)
    return base


@pytest.mark.django_db
@pytest.mark.parametrize('freq', ['weekly', 'monthly', 'quarterly', 'yearly'])
@pytest.mark.parametrize('status', ['active', 'trial', 'paused', 'cancelled', 'considering'])
def test_create_all_frequency_status_combinations(authenticated, freq, status):
    client, user = authenticated
    res = client.post(
        '/api/subscriptions/',
        data=json.dumps(_sub_payload(name=f'{freq}_{status}', billing_frequency=freq, status=status, is_trial=(status == 'trial'))),
        content_type='application/json',
    )
    assert res.status_code == 200
    assert SubscriptionEvent.objects.filter(user=user, event_type='created').count() == 1


@pytest.mark.django_db
def test_create_with_shares_and_oversplit_rejected(authenticated):
    client, _ = authenticated
    bad = client.post(
        '/api/subscriptions/',
        data=json.dumps(_sub_payload(
            amount='100.00',
            shares=[{'shared_with_name': 'Alice', 'share_amount': '60.00'}, {'shared_with_name': 'Bob', 'share_amount': '50.00'}],
        )),
        content_type='application/json',
    )
    assert bad.status_code == 400

    ok = client.post(
        '/api/subscriptions/',
        data=json.dumps(_sub_payload(
            amount='100.00',
            shares=[{'shared_with_name': 'Alice', 'share_amount': '60.00'}],
        )),
        content_type='application/json',
    )
    assert ok.status_code == 200
    sub_id = ok.json()['id']
    assert Decimal(str(ok.json()['your_share'])) == Decimal('40.00')

    shrink_bad = client.put(
        f'/api/subscriptions/{sub_id}',
        data=json.dumps({'amount': '50.00'}),
        content_type='application/json',
    )
    assert shrink_bad.status_code == 400


@pytest.mark.django_db
def test_status_transitions_price_drop_filters_and_review(authenticated):
    client, user = authenticated
    sub = Subscription.objects.create(
        user=user,
        name='FilterMe',
        amount=Decimal('500.00'),
        currency='INR',
        billing_frequency='monthly',
        next_renewal_date=date.today() + timedelta(days=10),
        category='entertainment',
        status='active',
    )

    assert client.put(f'/api/subscriptions/{sub.id}', data=json.dumps({'amount': '400.00'}), content_type='application/json').status_code == 200
    listed = client.get('/api/subscriptions/?status=active&category=entertainment&search=Filter').json()
    assert len(listed) == 1
    assert listed[0]['price_increased'] is False
    assert Decimal(str(listed[0]['previous_amount'])) == Decimal('500.00')

    for target_status, expected_event in [('paused', 'paused'), ('active', 'updated'), ('cancelled', 'cancelled'), ('active', 'reactivated')]:
        r = client.put(f'/api/subscriptions/{sub.id}', data=json.dumps({'status': target_status, 'notes': f'to-{target_status}'}), content_type='application/json')
        assert r.status_code == 200
        assert SubscriptionEvent.objects.filter(subscription=sub, event_type=expected_event).exists()

    Subscription.objects.filter(id=sub.id).update(updated_at=timezone.now() - timedelta(days=95))
    stale = client.get('/api/subscriptions/').json()[0]
    assert stale['needs_review'] is True
    reviewed = client.post(f'/api/subscriptions/{sub.id}/review')
    assert reviewed.status_code == 200
    assert reviewed.json()['needs_review'] is False


@pytest.mark.django_db
def test_duplicates_health_score_and_search(authenticated, monkeypatch):
    client, user = authenticated

    assert client.get('/api/subscriptions/health-score').json()['score'] == 100

    s1 = Subscription.objects.create(
        user=user, name='Netflix', amount=Decimal('649.00'), currency='INR',
        billing_frequency='monthly', next_renewal_date=date.today() + timedelta(days=5),
        category='entertainment', status='active', tags=['streaming', 'video'],
    )
    s2 = Subscription.objects.create(
        user=user, name='Hotstar', amount=Decimal('299.00'), currency='INR',
        billing_frequency='monthly', next_renewal_date=date.today() + timedelta(days=12),
        category='entertainment', status='active',
    )
    Subscription.objects.create(
        user=user, name='TrialApp', amount=Decimal('100.00'), currency='INR',
        billing_frequency='monthly', next_renewal_date=date.today() + timedelta(days=2),
        category='software', status='trial', is_trial=True, trial_end_date=date.today() + timedelta(days=2),
    )
    Subscription.objects.filter(id=s2.id).update(updated_at=timezone.now() - timedelta(days=100))
    SubscriptionEvent.objects.create(
        subscription=s1, user=user, event_type='price_changed',
        field_changed='amount', old_value={'amount': '499.00'}, new_value={'amount': '649.00'},
    )
    Subscription.objects.filter(id=s1.id).update(updated_at=timezone.now() - timedelta(days=1))

    dups = client.get('/api/subscriptions/duplicates').json()
    assert len(dups) == 1
    assert dups[0]['category'] == 'entertainment'
    assert dups[0]['combined_monthly'] == 948.0

    health = client.get('/api/subscriptions/health-score').json()
    assert health['score'] < 100
    assert health['breakdown']['stale_penalty'] > 0
    assert health['breakdown']['redundancy_penalty'] == 10
    assert health['breakdown']['trial_penalty'] == 10
    assert health['breakdown']['creep_penalty'] == 5

    # Search: empty returns all, keyword fallback matches tags, mocked Gemini matches exact ID
    assert len(client.post('/api/subscriptions/search', data=json.dumps({'query': ''}), content_type='application/json').json()) == 3
    kw = client.post('/api/subscriptions/search', data=json.dumps({'query': 'streaming'}), content_type='application/json').json()
    assert [x['name'] for x in kw] == ['Netflix']

    with override_settings(GEMINI_API_KEY='test-gemini-key'):
        fake_model = SimpleNamespace(generate_content=lambda p: SimpleNamespace(text=f'```json\n["{s2.id}"]\n```'))
        monkeypatch.setattr('google.generativeai.configure', lambda api_key: None)
        monkeypatch.setattr('google.generativeai.GenerativeModel', lambda name: fake_model)
        ai_res = client.post('/api/subscriptions/search', data=json.dumps({'query': 'cricket'}), content_type='application/json').json()
        assert [x['name'] for x in ai_res] == ['Hotstar']


@pytest.mark.django_db
def test_cross_user_idor_and_auxiliary_endpoints(authenticated):
    client, _ = authenticated
    other = User.objects.create_user(username='other@example.test', email='other@example.test', password='Password123!')
    UserSettings.objects.create(user=other)
    other_sub = Subscription.objects.create(
        user=other, name='OtherPrivate', amount=Decimal('250.00'), currency='INR',
        billing_frequency='monthly', next_renewal_date=date.today() + timedelta(days=5),
        category='cloud', status='active',
    )
    other_share = SubscriptionShare.objects.create(subscription=other_sub, shared_with_name='Peer', share_amount=Decimal('50.00'))

    assert client.get(f'/api/subscriptions/{other_sub.id}').status_code == 404
    assert client.put(f'/api/subscriptions/{other_sub.id}', data=json.dumps({'amount': '10.00'}), content_type='application/json').status_code == 404
    assert client.delete(f'/api/subscriptions/{other_sub.id}').status_code == 404
    assert client.post(f'/api/subscriptions/{other_sub.id}/review').status_code == 404
    assert client.get(f'/api/subscriptions/{other_sub.id}/shares').status_code == 404
    assert client.post(f'/api/subscriptions/{other_sub.id}/shares', data=json.dumps({'shared_with_name': 'X', 'share_amount': '10.00'}), content_type='application/json').status_code == 404
    assert client.delete(f'/api/subscriptions/{other_sub.id}/shares/{other_share.id}').status_code == 404

    KnownService.objects.create(name='Spotify', category='music', default_cost=Decimal('119.00'), currency='INR')
    assert len(client.get('/api/subscriptions/known-services').json()) == 1
    assert len(client.get('/api/services/search?q=Spot').json()) == 1
    assert client.get('/api/config/features').json() == {'email_scan': False, 'bank_link': False}


@pytest.mark.django_db
def test_n_plus_one_query_bounds(authenticated, django_assert_max_num_queries):
    client, user = authenticated
    subs = [
        Subscription(
            user=user, name=f'Perf_{i}', amount=Decimal('100.00'), currency='INR',
            billing_frequency='monthly', next_renewal_date=date.today() + timedelta(days=5),
            category='software', status='active',
        )
        for i in range(40)
    ]
    Subscription.objects.bulk_create(subs)
    created = list(Subscription.objects.filter(user=user))
    SubscriptionShare.objects.bulk_create([
        SubscriptionShare(subscription=s, shared_with_name='A', share_amount=Decimal('20.00')) for s in created
    ])
    SubscriptionEvent.objects.bulk_create([
        SubscriptionEvent(subscription=s, user=user, event_type='price_changed', old_value={'amount': '80.00'}, new_value={'amount': '100.00'})
        for s in created
    ])

    with django_assert_max_num_queries(4):
        assert client.get('/api/subscriptions/').status_code == 200
    with django_assert_max_num_queries(5):
        assert client.get('/api/subscriptions/summary').status_code == 200
