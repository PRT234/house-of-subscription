from datetime import date, datetime, timedelta, timezone as dt_timezone
from decimal import Decimal
import pytest
from django.conf import settings
from django.core.cache import cache

from accounts.models import User
from subscriptions.models import KnownService, Subscription, SubscriptionEvent, UserSettings


@pytest.mark.django_db
def test_daily_jobs_notifications_rollover_and_idempotency(client, monkeypatch):
    today = date(2026, 6, 7)  # Sunday
    now_dt = datetime(2026, 6, 7, 9, 0, tzinfo=dt_timezone.utc)
    monkeypatch.setattr('subscriptions.jobs_api.timezone.now', lambda: now_dt)
    monkeypatch.setattr('subscriptions.jobs_api.timezone.localdate', lambda: today)

    user = User.objects.create_user(username='jobs@example.test', email='jobs@example.test', password='Password123!', display_name='Jobs User')
    UserSettings.objects.create(user=user, currency='INR', reminder_days=3, notifications_enabled=True)
    KnownService.objects.create(name='TrialTool', category='software', cancel_url='https://cancel.example.test')

    Subscription.objects.create(
        user=user, name='TrialTool', amount=Decimal('200.00'), currency='INR',
        billing_frequency='monthly', next_renewal_date=today + timedelta(days=3),
        category='software', status='trial', is_trial=True, trial_end_date=today + timedelta(days=3),
    )
    Subscription.objects.create(
        user=user, name='ReminderSub', amount=Decimal('300.00'), currency='INR',
        billing_frequency='monthly', next_renewal_date=today + timedelta(days=3),
        category='cloud', status='active',
    )
    Subscription.objects.create(
        user=user, name='TomorrowSub', amount=Decimal('150.00'), currency='INR',
        billing_frequency='monthly', next_renewal_date=today + timedelta(days=1),
        category='music', status='active',
    )
    overdue = Subscription.objects.create(
        user=user, name='OverdueSub', amount=Decimal('100.00'), currency='INR',
        billing_frequency='monthly', next_renewal_date=today - timedelta(days=35),
        category='software', status='active',
    )
    cache.set(f'summary_{user.id}', {'stale': True}, timeout=120)

    sent_emails = []
    sent_pushes = []
    monkeypatch.setattr('subscriptions.jobs_api._send_email', lambda to, subj, body: sent_emails.append((to, subj)) or True)
    monkeypatch.setattr('subscriptions.jobs_api._send_push', lambda uid, title, body, url: sent_pushes.append((uid, title)) or 1)

    res1 = client.post('/api/jobs/run-daily', HTTP_AUTHORIZATION=f'Bearer {settings.CRON_SECRET_KEY}')
    assert res1.status_code == 200
    assert len(sent_emails) == 3  # trial + renewal + Sunday weekly digest
    assert len(sent_pushes) == 1  # tomorrow push

    overdue.refresh_from_db()
    assert overdue.next_renewal_date > today
    assert SubscriptionEvent.objects.filter(subscription=overdue, field_changed='next_renewal_date').count() == 1
    assert cache.get(f'summary_{user.id}') is None

    # Repeat run on the same day must not duplicate emails, pushes, or rollovers
    res2 = client.post('/api/jobs/run-daily', HTTP_AUTHORIZATION=f'Bearer {settings.CRON_SECRET_KEY}')
    assert res2.status_code == 200
    assert len(sent_emails) == 3
    assert len(sent_pushes) == 1
    assert SubscriptionEvent.objects.filter(subscription=overdue, field_changed='next_renewal_date').count() == 1


@pytest.mark.django_db
def test_daily_jobs_monthly_report_on_first_of_month(client, monkeypatch):
    today = date(2026, 7, 1)  # Wednesday, 1st of month
    now_dt = datetime(2026, 7, 1, 9, 0, tzinfo=dt_timezone.utc)
    monkeypatch.setattr('subscriptions.jobs_api.timezone.now', lambda: now_dt)
    monkeypatch.setattr('subscriptions.jobs_api.timezone.localdate', lambda: today)

    user = User.objects.create_user(username='monthly@example.test', email='monthly@example.test', password='Password123!')
    UserSettings.objects.create(user=user, currency='INR', reminder_days=3, notifications_enabled=True)
    sub = Subscription.objects.create(
        user=user, name='USDCloud', amount=Decimal('10.00'), currency='USD',
        billing_frequency='monthly', next_renewal_date=today + timedelta(days=10),
        category='cloud', status='active',
    )
    SubscriptionEvent.objects.create(
        subscription=sub, user=user, event_type='price_changed',
        field_changed='amount', old_value={'amount': '8.00'}, new_value={'amount': '10.00'},
    )
    monkeypatch.setattr('subscriptions.fx_service.convert_amount', lambda amt, src, dst: amt * Decimal('80'))

    bodies = []
    monkeypatch.setattr('subscriptions.jobs_api._send_email', lambda to, subj, body: bodies.append((subj, body)) or True)
    monkeypatch.setattr('subscriptions.jobs_api._send_push', lambda *args: 0)

    res = client.post('/api/jobs/run-daily', HTTP_AUTHORIZATION=f'Bearer {settings.CRON_SECRET_KEY}')
    assert res.status_code == 200
    assert len(bodies) == 1
    assert 'Monthly Financial Report' in bodies[0][0]
    assert 'INR 800.00' in bodies[0][1]
    assert '8.00 → 10.00' in bodies[0][1]
