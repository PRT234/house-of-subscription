from datetime import datetime, timedelta, timezone
import json
import jwt
import pytest
from django.conf import settings
from django.test import override_settings

from accounts.models import User
from accounts.services import create_access_token


@pytest.mark.django_db
def test_signup_validation_and_conflict(client):
    short = client.post(
        '/api/auth/signup',
        data=json.dumps({'email': 'short@example.test', 'password': '123', 'display_name': 'Short'}),
        content_type='application/json',
    )
    assert short.status_code == 400

    ok = client.post(
        '/api/auth/signup',
        data=json.dumps({'email': 'User@Example.Test', 'password': 'StrongPassword123!', 'display_name': 'Test'}),
        content_type='application/json',
    )
    assert ok.status_code == 200
    body = ok.json()
    assert body['access_token']
    assert body['user']['email'] == 'user@example.test'

    dup = client.post(
        '/api/auth/signup',
        data=json.dumps({'email': 'user@example.test', 'password': 'StrongPassword123!', 'display_name': 'Dup'}),
        content_type='application/json',
    )
    assert dup.status_code == 409


@pytest.mark.django_db
def test_login_success_and_rejections(client):
    user = User.objects.create_user(
        username='login@example.test',
        email='login@example.test',
        password='ValidPassword123!',
        display_name='Login User',
    )
    ok = client.post(
        '/api/auth/login',
        data=json.dumps({'email': 'LOGIN@example.test', 'password': 'ValidPassword123!'}),
        content_type='application/json',
    )
    assert ok.status_code == 200
    assert ok.json()['user']['email'] == 'login@example.test'

    wrong = client.post(
        '/api/auth/login',
        data=json.dumps({'email': 'login@example.test', 'password': 'wrong'}),
        content_type='application/json',
    )
    assert wrong.status_code == 401

    missing = client.post(
        '/api/auth/login',
        data=json.dumps({'email': 'nobody@example.test', 'password': 'ValidPassword123!'}),
        content_type='application/json',
    )
    assert missing.status_code == 401

    user.is_active = False
    user.save(update_fields=['is_active'])
    inactive = client.post(
        '/api/auth/login',
        data=json.dumps({'email': 'login@example.test', 'password': 'ValidPassword123!'}),
        content_type='application/json',
    )
    assert inactive.status_code == 401


@pytest.mark.django_db
def test_google_auth_verified_unverified_and_inactive(client, monkeypatch):
    with override_settings(GOOGLE_CLIENT_ID='client-id.apps.googleusercontent.com'):
        monkeypatch.setattr(
            'accounts.services.google_id_token.verify_oauth2_token',
            lambda tok, req, cid: {'email': 'g@example.test', 'email_verified': True, 'name': 'Google User', 'picture': 'https://img.example.test/a.png'},
        )
        res = client.post(
            '/api/auth/google',
            data=json.dumps({'id_token': 'valid-id-token'}),
            content_type='application/json',
        )
        assert res.status_code == 200
        assert res.json()['user']['auth_provider'] == 'google'

        User.objects.filter(email='g@example.test').update(is_active=False)
        blocked = client.post(
            '/api/auth/google',
            data=json.dumps({'id_token': 'valid-id-token'}),
            content_type='application/json',
        )
        assert blocked.status_code == 401

        monkeypatch.setattr(
            'accounts.services.google_id_token.verify_oauth2_token',
            lambda tok, req, cid: {'email': 'unverified@example.test', 'email_verified': False},
        )
        unverified = client.post(
            '/api/auth/google',
            data=json.dumps({'id_token': 'unverified-token'}),
            content_type='application/json',
        )
        assert unverified.status_code == 401

    with override_settings(GOOGLE_CLIENT_ID=''):
        unconfigured = client.post(
            '/api/auth/google',
            data=json.dumps({'id_token': 'any'}),
            content_type='application/json',
        )
        assert unconfigured.status_code == 401


@pytest.mark.django_db
def test_jwt_tampering_expiry_and_inactive_rejected(client):
    user = User.objects.create_user(username='jwt@example.test', email='jwt@example.test', password='Password123!')
    forged = jwt.encode({'sub': str(user.id), 'email': user.email}, 'wrong-secret-key-at-least-32-chars', algorithm='HS256')
    assert client.get('/api/subscriptions/', HTTP_AUTHORIZATION=f'Bearer {forged}').status_code == 401
    assert client.get('/api/subscriptions/', HTTP_AUTHORIZATION='Bearer garbage.token').status_code == 401

    expired = jwt.encode(
        {'sub': str(user.id), 'exp': datetime.now(timezone.utc) - timedelta(minutes=5)},
        settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM,
    )
    assert client.get('/api/subscriptions/', HTTP_AUTHORIZATION=f'Bearer {expired}').status_code == 401

    no_sub = jwt.encode({'email': user.email}, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    assert client.get('/api/subscriptions/', HTTP_AUTHORIZATION=f'Bearer {no_sub}').status_code == 401

    valid = create_access_token(str(user.id), user.email)
    assert client.get('/api/auth/me', HTTP_AUTHORIZATION=f'Bearer {valid}').status_code == 200
    user.is_active = False
    user.save(update_fields=['is_active'])
    assert client.get('/api/auth/me', HTTP_AUTHORIZATION=f'Bearer {valid}').status_code == 401


@pytest.mark.django_db
def test_login_rate_limit_enforced_when_enabled(client):
    User.objects.create_user(username='rl@example.test', email='rl@example.test', password='Password123!')
    with override_settings(RATE_LIMIT_ENABLED=True):
        for _ in range(15):
            r = client.post(
                '/api/auth/login',
                data=json.dumps({'email': 'rl@example.test', 'password': 'wrong'}),
                content_type='application/json',
            )
            assert r.status_code == 401
        limited = client.post(
            '/api/auth/login',
            data=json.dumps({'email': 'rl@example.test', 'password': 'wrong'}),
            content_type='application/json',
        )
        assert limited.status_code == 429
