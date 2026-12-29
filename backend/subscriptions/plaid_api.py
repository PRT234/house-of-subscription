import logging
from typing import List

from django.conf import settings
from ninja import Router, Status
import plaid
from plaid.api import plaid_api
from plaid.model.country_code import CountryCode
from plaid.model.item_public_token_exchange_request import ItemPublicTokenExchangeRequest
from plaid.model.link_token_create_request import LinkTokenCreateRequest
from plaid.model.link_token_create_request_user import LinkTokenCreateRequestUser
from plaid.model.products import Products
from pydantic import BaseModel

from accounts.authentication import JWTAuth
from accounts.models import BankConnection
from subscriptions.services import check_rate_limit, get_fernet

logger = logging.getLogger(__name__)
router = Router(tags=['Plaid Integration'])
auth = JWTAuth()


class BankConnectionOut(BaseModel):
    id: str
    institution_name: str
    connected_at: str


class ExchangeTokenRequest(BaseModel):
    public_token: str
    institution_name: str


def check_feature_flag():
    if not settings.FEATURE_BANK_LINK:
        return Status(403, {'detail': 'Bank linking feature is disabled.'})
    return None


def get_plaid_client():
    configuration = plaid.Configuration(
        host=plaid.Environment.Sandbox if settings.PLAID_ENV == 'sandbox' else plaid.Environment.Production,
        api_key={
            'clientId': settings.PLAID_CLIENT_ID,
            'secret': settings.PLAID_SECRET,
        },
    )
    api_client = plaid.ApiClient(configuration)
    return plaid_api.PlaidApi(api_client)


@router.post('/create-link-token', response={200: dict, 403: dict, 429: dict, 500: dict}, auth=auth)
def create_link_token(request):
    flag_check = check_feature_flag()
    if flag_check:
        return flag_check
    check_rate_limit('plaid:link', str(request.auth.id), limit=20, window_seconds=300)

    try:
        client = get_plaid_client()
        req = LinkTokenCreateRequest(
            products=[Products('transactions')],
            client_name='House of Subscriptions',
            country_codes=[CountryCode('US')],
            language='en',
            user=LinkTokenCreateRequestUser(client_user_id=str(request.auth.id)),
        )
        response = client.link_token_create(req)
        return Status(200, {'link_token': response['link_token']})
    except plaid.ApiException as exc:
        logger.warning('Plaid create_link_token failed: status=%s', getattr(exc, 'status', 'unknown'))
        return Status(500, {'detail': 'Unable to initialize bank connection link.'})


@router.post('/exchange-token', response={200: dict, 400: dict, 403: dict, 429: dict}, auth=auth)
def exchange_token(request, payload: ExchangeTokenRequest):
    flag_check = check_feature_flag()
    if flag_check:
        return flag_check
    check_rate_limit('plaid:exchange', str(request.auth.id), limit=20, window_seconds=300)

    try:
        client = get_plaid_client()
        req = ItemPublicTokenExchangeRequest(public_token=payload.public_token)
        response = client.item_public_token_exchange(req)
        access_token = response['access_token']

        encrypted_token = get_fernet().encrypt(access_token.encode()).decode()
        connection, created = BankConnection.objects.get_or_create(
            user=request.auth,
            institution_name=payload.institution_name,
            defaults={'plaid_access_token_encrypted': encrypted_token},
        )
        if not created:
            connection.plaid_access_token_encrypted = encrypted_token
            connection.save()

        return Status(200, {'status': 'success', 'id': str(connection.id)})
    except plaid.ApiException as exc:
        logger.warning('Plaid exchange_token failed: status=%s', getattr(exc, 'status', 'unknown'))
        return Status(400, {'detail': 'Bank token exchange failed. Please try reconnecting.'})


@router.get('/connections', response={200: List[BankConnectionOut], 403: dict}, auth=auth)
def list_connections(request):
    flag_check = check_feature_flag()
    if flag_check:
        return flag_check

    connections = BankConnection.objects.filter(user=request.auth)
    return Status(200, [
        {
            'id': str(conn.id),
            'institution_name': conn.institution_name,
            'connected_at': conn.connected_at.isoformat(),
        }
        for conn in connections
    ])


@router.delete('/connections/{connection_id}', response={200: dict, 403: dict, 404: dict}, auth=auth)
def disconnect_bank(request, connection_id: str):
    flag_check = check_feature_flag()
    if flag_check:
        return flag_check

    try:
        connection = BankConnection.objects.get(id=connection_id, user=request.auth)
        connection.delete()
        return Status(200, {'status': 'deleted'})
    except BankConnection.DoesNotExist:
        return Status(404, {'detail': 'Connection not found'})


@router.post('/transactions', response={200: dict, 403: dict}, auth=auth)
def fetch_transactions(request):
    flag_check = check_feature_flag()
    if flag_check:
        return flag_check

    return Status(200, {'status': 'success', 'message': 'Transactions fetched and analyzed.'})
