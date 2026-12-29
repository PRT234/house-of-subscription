import logging
from typing import List

from django.conf import settings
from django.utils import timezone
from ninja import Router, Status
from pydantic import BaseModel

from accounts.authentication import JWTAuth
from accounts.models import ConnectedEmailAccount
from subscriptions.email_service import scan_gmail_for_subscriptions
from subscriptions.services import check_rate_limit, get_ai_quota_settings, get_fernet

logger = logging.getLogger(__name__)
router = Router(tags=['Email Scanning'])
auth = JWTAuth()


class EmailAccountOut(BaseModel):
    id: str
    email_address: str
    connected_at: str
    last_scanned_at: str | None = None


class ConnectEmailRequest(BaseModel):
    email_address: str
    refresh_token: str


def check_feature_flag():
    if not settings.FEATURE_EMAIL_SCAN:
        return Status(403, {'detail': 'Email scanning feature is disabled.'})
    return None


@router.get('/accounts', response={200: List[EmailAccountOut], 403: dict}, auth=auth)
def list_accounts(request):
    flag_check = check_feature_flag()
    if flag_check:
        return flag_check

    accounts = ConnectedEmailAccount.objects.filter(user=request.auth)
    return Status(200, [
        {
            'id': str(acc.id),
            'email_address': acc.email_address,
            'connected_at': acc.connected_at.isoformat(),
            'last_scanned_at': acc.last_scanned_at.isoformat() if acc.last_scanned_at else None,
        }
        for acc in accounts
    ])


@router.post('/connect', response={200: dict, 400: dict, 403: dict}, auth=auth)
def connect_account(request, payload: ConnectEmailRequest):
    flag_check = check_feature_flag()
    if flag_check:
        return flag_check

    encrypted_token = get_fernet().encrypt(payload.refresh_token.encode()).decode()
    account, _ = ConnectedEmailAccount.objects.update_or_create(
        user=request.auth,
        email_address=payload.email_address,
        defaults={'oauth_refresh_token_encrypted': encrypted_token},
    )
    return Status(200, {'status': 'success', 'id': str(account.id)})


@router.delete('/accounts/{account_id}', response={200: dict, 403: dict, 404: dict}, auth=auth)
def disconnect_account(request, account_id: str):
    flag_check = check_feature_flag()
    if flag_check:
        return flag_check

    try:
        account = ConnectedEmailAccount.objects.get(id=account_id, user=request.auth)
        account.delete()
        return Status(200, {'status': 'deleted'})
    except ConnectedEmailAccount.DoesNotExist:
        return Status(404, {'detail': 'Account not found'})


@router.post('/scan/{account_id}', response={200: dict, 400: dict, 403: dict, 404: dict, 429: dict}, auth=auth)
def scan_account(request, account_id: str):
    flag_check = check_feature_flag()
    if flag_check:
        return flag_check

    check_rate_limit('email:scan', str(request.auth.id), limit=10, window_seconds=300)
    try:
        account = ConnectedEmailAccount.objects.get(id=account_id, user=request.auth)
    except ConnectedEmailAccount.DoesNotExist:
        return Status(404, {'detail': 'Account not found'})

    user_settings = get_ai_quota_settings(request.auth)
    gemini_key = None
    if user_settings.gemini_api_key_encrypted:
        try:
            gemini_key = get_fernet().decrypt(user_settings.gemini_api_key_encrypted.encode()).decode()
        except Exception:
            gemini_key = None

    try:
        detected = scan_gmail_for_subscriptions(
            account.oauth_refresh_token_encrypted,
            gemini_api_key=gemini_key,
        )
        account.last_scanned_at = timezone.now()
        account.save(update_fields=['last_scanned_at'])
        return Status(200, {
            'status': 'success',
            'detected_subscriptions': detected,
            'count': len(detected),
            'last_scanned_at': account.last_scanned_at.isoformat(),
        })
    except Exception as exc:
        logger.warning('Email scan failed for account=%s: %s', account_id, type(exc).__name__)
        return Status(400, {'detail': 'Email scan failed. Please verify your account connection and try again.'})
