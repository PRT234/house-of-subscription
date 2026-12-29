from datetime import timedelta
import json
import os
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import httpx
import plaid
import pytest
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import override_settings
from django.utils import timezone

from accounts.models import BankConnection, ConnectedEmailAccount, User
from subscriptions.models import KnownService, PushSubscription, UserSettings
from subscriptions.services import (
    annual_cost,
    get_ai_quota_settings,
    get_fernet,
    monthly_cost,
    send_resend_email,
)


@pytest.mark.django_db
def test_statement_import_validations_quota_and_ai(authenticated, monkeypatch):
    client, user = authenticated

    too_big = SimpleUploadedFile('big.csv', b'a' * (5 * 1024 * 1024 + 1), content_type='text/csv')
    assert client.post('/api/import/statement', data={'file': too_big}).status_code == 400

    bad_ext = SimpleUploadedFile('bad.exe', b'MZ', content_type='application/octet-stream')
    assert client.post('/api/import/statement', data={'file': bad_ext}).status_code == 400

    empty_csv = SimpleUploadedFile('empty.csv', b'   ', content_type='text/csv')
    assert client.post('/api/import/statement', data={'file': empty_csv}).status_code == 400

    bad_pdf = SimpleUploadedFile('broken.pdf', b'not-a-pdf', content_type='application/pdf')
    assert client.post('/api/import/statement', data={'file': bad_pdf}).status_code == 400

    # No key configured
    csv_file = SimpleUploadedFile('stmt.csv', b'Netflix,649,INR', content_type='text/csv')
    with override_settings(GEMINI_API_KEY=''):
        assert client.post('/api/import/statement', data={'file': csv_file}).status_code == 400

    # Quota limit reached
    us = UserSettings.objects.get(user=user)
    us.ai_imports_used = 10
    us.ai_imports_reset_at = timezone.now()
    us.save()
    csv_file2 = SimpleUploadedFile('stmt.csv', b'Netflix,649,INR', content_type='text/csv')
    with override_settings(GEMINI_API_KEY='platform-key'):
        assert client.post('/api/import/statement', data={'file': csv_file2}).status_code == 429

    # Valid BYOK encrypted key & Gemini extraction
    us.gemini_api_key_encrypted = get_fernet().encrypt(b'byok-secret').decode()
    us.ai_imports_used = 0
    us.save()

    fake_model = SimpleNamespace(
        generate_content=lambda p: SimpleNamespace(
            text='```json\n[{"merchant":"Netflix","amount":649,"currency":"INR","date":"2026-01-01","frequency_guess":"monthly"}]\n```'
        )
    )
    monkeypatch.setattr('google.generativeai.configure', lambda api_key: None)
    monkeypatch.setattr('google.generativeai.GenerativeModel', lambda name: fake_model)
    ok_csv = SimpleUploadedFile('stmt.csv', b'Netflix 649 INR', content_type='text/csv')
    ok_res = client.post('/api/import/statement', data={'file': ok_csv})
    assert ok_res.status_code == 200
    assert ok_res.json()[0]['merchant'] == 'Netflix'

    # Corrupted stored ciphertext returns safe 400 without leaking traceback
    us.gemini_api_key_encrypted = 'invalid-ciphertext'
    us.save()
    bad_key_res = client.post('/api/import/statement', data={'file': SimpleUploadedFile('stmt.csv', b'Spotify', content_type='text/csv')})
    assert bad_key_res.status_code == 400


@pytest.mark.django_db
def test_settings_endpoints_and_quota_reset(authenticated):
    client, user = authenticated
    res = client.get('/api/settings/')
    assert res.status_code == 200
    assert res.json()['currency'] == 'INR'

    bad = client.put('/api/settings/', data=json.dumps({'reminder_days': 99}), content_type='application/json')
    assert bad.status_code == 422

    upd = client.put('/api/settings/', data=json.dumps({'currency': 'usd', 'reminder_days': 5, 'notifications_enabled': False}), content_type='application/json')
    assert upd.status_code == 200
    assert upd.json()['currency'] == 'USD'

    key_res = client.post('/api/settings/gemini-key', data=json.dumps({'api_key': 'AIzaSyTestSecretKey'}), content_type='application/json')
    assert key_res.status_code == 200
    assert key_res.json()['has_own_key'] is True

    us = UserSettings.objects.get(user=user)
    assert us.gemini_api_key_encrypted != 'AIzaSyTestSecretKey'
    assert get_fernet().decrypt(us.gemini_api_key_encrypted.encode()).decode() == 'AIzaSyTestSecretKey'

    del_res = client.delete('/api/settings/gemini-key')
    assert del_res.status_code == 200
    assert del_res.json()['has_own_key'] is False

    # Monthly AI quota reset check
    us.ai_imports_used = 7
    us.ai_imports_reset_at = timezone.now() - timedelta(days=40)
    us.save()
    refreshed = get_ai_quota_settings(user)
    assert refreshed.ai_imports_used == 0


@pytest.mark.django_db
def test_push_notifications_and_pruning(authenticated, monkeypatch):
    client, user = authenticated
    with override_settings(VAPID_PUBLIC_KEY='test-pub-key', VAPID_PRIVATE_KEY='test-priv-key'):
        assert client.get('/api/notifications/vapid-public-key').json() == {'public_key': 'test-pub-key'}
        payload = {'endpoint': 'https://push.example.test/1', 'p256dh_key': 'p256', 'auth_key': 'auth'}
        assert client.post('/api/notifications/subscribe', data=json.dumps(payload), content_type='application/json').status_code == 201
        assert client.post('/api/notifications/subscribe', data=json.dumps(payload), content_type='application/json').status_code == 200

        from pywebpush import WebPushException
        from subscriptions.push_service import send_push_notification

        monkeypatch.setattr('pywebpush.webpush', Mock(return_value=None))
        assert send_push_notification(user.id, 'Title', 'Body') == 1

        gone = WebPushException('Gone')
        gone.response = SimpleNamespace(status_code=410)
        monkeypatch.setattr('pywebpush.webpush', Mock(side_effect=gone))
        assert send_push_notification(user.id, 'Title', 'Body') == 0
        assert not PushSubscription.objects.filter(user=user).exists()

        assert client.post('/api/notifications/subscribe', data=json.dumps(payload), content_type='application/json').status_code == 201
        assert client.delete('/api/notifications/unsubscribe', data=json.dumps(payload), content_type='application/json').status_code == 200
        assert not PushSubscription.objects.filter(user=user).exists()


@pytest.mark.django_db
def test_email_and_plaid_enabled_flows(authenticated, monkeypatch):
    client, user = authenticated
    other = User.objects.create_user(username='other2@example.test', email='other2@example.test', password='Password123!')

    with override_settings(FEATURE_EMAIL_SCAN=True, FEATURE_BANK_LINK=True):
        conn_res = client.post(
            '/api/email/connect',
            data=json.dumps({'email_address': 'me@gmail.com', 'refresh_token': 'refresh-123'}),
            content_type='application/json',
        )
        assert conn_res.status_code == 200
        acc_id = conn_res.json()['id']
        assert len(client.get('/api/email/accounts').json()) == 1

        scan_res = client.post(f'/api/email/scan/{acc_id}')
        assert scan_res.status_code == 200
        assert scan_res.json()['status'] == 'success'
        assert scan_res.json()['count'] >= 1

        other_acc = ConnectedEmailAccount.objects.create(user=other, email_address='other@gmail.com', oauth_refresh_token_encrypted='x')
        assert client.delete(f'/api/email/accounts/{other_acc.id}').status_code == 404
        assert client.delete(f'/api/email/accounts/{acc_id}').status_code == 200

        fake_plaid = SimpleNamespace(
            link_token_create=lambda req: {'link_token': 'link-sandbox-1'},
            item_public_token_exchange=lambda req: {'access_token': 'access-sandbox-1'},
        )
        monkeypatch.setattr('subscriptions.plaid_api.get_plaid_client', lambda: fake_plaid)
        assert client.post('/api/plaid/create-link-token').json()['link_token'] == 'link-sandbox-1'
        ex = client.post('/api/plaid/exchange-token', data=json.dumps({'public_token': 'pub-1', 'institution_name': 'Chase'}), content_type='application/json')
        assert ex.status_code == 200
        bank_id = ex.json()['id']
        assert len(client.get('/api/plaid/connections').json()) == 1
        assert client.post('/api/plaid/transactions').status_code == 200

        other_bank = BankConnection.objects.create(user=other, institution_name='Citi', plaid_access_token_encrypted='y')
        assert client.delete(f'/api/plaid/connections/{other_bank.id}').status_code == 404
        assert client.delete(f'/api/plaid/connections/{bank_id}').status_code == 200

        monkeypatch.setattr('subscriptions.plaid_api.get_plaid_client', lambda: SimpleNamespace(link_token_create=Mock(side_effect=plaid.ApiException('bad'))))
        assert client.post('/api/plaid/create-link-token').status_code == 500


def test_send_resend_email_outcomes(monkeypatch):
    with override_settings(RESEND_API_KEY='re_test_123'):
        monkeypatch.setattr('subscriptions.services.httpx.post', Mock(return_value=SimpleNamespace(status_code=200)))
        assert send_resend_email('a@example.test', 'Subj', 'Body') is True

        monkeypatch.setattr('subscriptions.services.httpx.post', Mock(return_value=SimpleNamespace(status_code=500)))
        assert send_resend_email('a@example.test', 'Subj', 'Body') is False

        monkeypatch.setattr('subscriptions.services.httpx.post', Mock(side_effect=httpx.ConnectError('offline')))
        assert send_resend_email('a@example.test', 'Subj', 'Body') is False

    with override_settings(RESEND_API_KEY='', DEBUG=False, TESTING=False):
        assert send_resend_email('a@example.test', 'Subj', 'Body') is False


@pytest.mark.django_db
def test_management_commands_and_production_settings_guard(capsys):
    call_command('seed_services')
    count_after_first = KnownService.objects.count()
    assert count_after_first > 0
    call_command('seed_services')
    assert KnownService.objects.count() == count_after_first

    call_command('generate_vapid_keys')
    out = capsys.readouterr().out
    assert 'VAPID_PUBLIC_KEY=' in out
    assert 'VAPID_PRIVATE_KEY=' in out

    env = os.environ.copy()
    env['DEBUG'] = 'False'
    env['CRON_SECRET_KEY'] = 'valid-cron'
    env['DJANGO_SECRET_KEY'] = 'change-me-in-production'
    env['DJANGO_SETTINGS_MODULE'] = 'hos_project.settings'
    proc = subprocess.run(
        [sys.executable, '-c', 'import django; django.setup()'],
        env=env,
        cwd=str(settings.BASE_DIR),
        capture_output=True,
        text=True,
    )
    assert proc.returncode != 0
    assert 'ImproperlyConfigured' in proc.stderr


def test_gmail_service_live_path_and_cost_helpers(monkeypatch):
    assert round(monthly_cost(52, 'weekly'), 2) == round(52 * 52 / 12, 2)
    assert round(monthly_cost(300, 'quarterly'), 2) == 100.0
    assert round(monthly_cost(1200, 'yearly'), 2) == 100.0
    assert annual_cost(10, 'weekly') == 520.0
    assert annual_cost(100, 'quarterly') == 400.0
    assert annual_cost(500, 'yearly') == 500.0

    from subscriptions.email_service import scan_gmail_for_subscriptions

    encrypted = get_fernet().encrypt(b'refresh-tok').decode()
    fake_msg_list = SimpleNamespace(execute=lambda: {'messages': [{'id': 'm1'}]})
    fake_msg_get = SimpleNamespace(
        execute=lambda: {
            'payload': {'headers': [{'name': 'Subject', 'value': 'Netflix Receipt'}]},
            'snippet': 'Charged INR 649',
        }
    )
    fake_users = SimpleNamespace(
        messages=lambda: SimpleNamespace(list=lambda **kw: fake_msg_list, get=lambda **kw: fake_msg_get)
    )
    fake_service = SimpleNamespace(users=lambda: fake_users)

    with override_settings(GOOGLE_CLIENT_ID='cid', GOOGLE_CLIENT_SECRET='csec', GEMINI_API_KEY='gkey'):
        monkeypatch.setattr('subscriptions.email_service.build', lambda *a, **kw: fake_service)
        monkeypatch.setattr('google.generativeai.configure', lambda api_key: None)
        monkeypatch.setattr(
            'google.generativeai.GenerativeModel',
            lambda name: SimpleNamespace(
                generate_content=lambda p: SimpleNamespace(
                    text='```json\n[{"merchant":"Netflix","amount":649,"currency":"INR","frequency":"monthly","date":"2026-06-01","confidence":0.9}]\n```'
                )
            ),
        )
        items = scan_gmail_for_subscriptions(encrypted)
        assert len(items) == 1
        assert items[0]['merchant'] == 'Netflix'
