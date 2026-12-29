import json
import logging
from datetime import datetime

from django.conf import settings
import google.generativeai as genai
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

from subscriptions.services import get_fernet

logger = logging.getLogger(__name__)


def scan_gmail_for_subscriptions(encrypted_token: str, gemini_api_key: str = None) -> list:
    """Scan a connected Gmail account for subscription receipts using Gemini."""
    refresh_token = get_fernet().decrypt(encrypted_token.encode()).decode()

    client_id = getattr(settings, 'GOOGLE_CLIENT_ID', '')
    client_secret = getattr(settings, 'GOOGLE_CLIENT_SECRET', '')

    if not client_id or not client_secret:
        if getattr(settings, 'DEBUG', False) or getattr(settings, 'TESTING', False):
            logger.info('Gmail scan running in dev/test simulation mode (Google OAuth credentials unset)')
            return [
                {
                    'merchant': 'Netflix India',
                    'amount': 649.00,
                    'currency': 'INR',
                    'frequency': 'monthly',
                    'date': datetime.now().strftime('%Y-%m-%d'),
                    'confidence': 0.95,
                },
                {
                    'merchant': 'Spotify AB',
                    'amount': 119.00,
                    'currency': 'INR',
                    'frequency': 'monthly',
                    'date': datetime.now().strftime('%Y-%m-%d'),
                    'confidence': 0.92,
                },
            ]
        raise ValueError('Google Client ID and Secret are not configured.')

    creds = Credentials(
        None,
        refresh_token=refresh_token,
        token_uri='https://oauth2.googleapis.com/token',
        client_id=client_id,
        client_secret=client_secret,
    )
    service = build('gmail', 'v1', credentials=creds)

    query = 'subject:(receipt OR invoice OR subscription OR "renewed" OR "billed" OR "payment") newer_than:45d'
    results = service.users().messages().list(userId='me', q=query, maxResults=15).execute()
    messages = results.get('messages', [])
    if not messages:
        return []

    email_snippets = []
    for msg in messages:
        try:
            msg_data = service.users().messages().get(
                userId='me',
                id=msg['id'],
                format='metadata',
                metadataHeaders=['Subject', 'From', 'Date'],
            ).execute()
            headers = {h['name']: h['value'] for h in msg_data.get('payload', {}).get('headers', [])}
            email_snippets.append({
                'id': msg['id'],
                'subject': headers.get('Subject', ''),
                'from': headers.get('From', ''),
                'date': headers.get('Date', ''),
                'snippet': msg_data.get('snippet', '')[:400],
            })
        except Exception as exc:
            logger.warning('Failed to read Gmail message %s: %s', msg.get('id'), type(exc).__name__)

    if not email_snippets:
        return []

    api_key = gemini_api_key or getattr(settings, 'GEMINI_API_KEY', '')
    if not api_key:
        logger.warning('Email receipt parsing skipped: GEMINI_API_KEY not configured')
        return []

    genai.configure(api_key=api_key)
    try:
        model = genai.GenerativeModel('gemini-2.0-flash')
    except Exception:
        model = genai.GenerativeModel('gemini-1.5-flash')

    prompt = (
        'You are an expert financial receipt analyzer. Given these email receipt metadata and snippets, '
        'identify recurring subscription payments (e.g. Netflix, Spotify, Prime, AWS, SaaS tools, gym memberships). '
        'Return ONLY a clean JSON array with no markdown code blocks, matching this exact shape: '
        '[{"merchant": string, "amount": number, "currency": string, "frequency": "monthly"|"yearly"|"weekly"|"quarterly", "date": "YYYY-MM-DD", "confidence": number}]. '
        'If no subscriptions are found, return [].\n\n'
        f'Email Data:\n{json.dumps(email_snippets)}'
    )

    resp = model.generate_content(prompt)
    raw = (resp.text or '').strip()
    if raw.startswith('```'):
        lines = raw.splitlines()
        if lines and lines[0].startswith('```'):
            lines = lines[1:]
        if lines and lines[-1].startswith('```'):
            lines = lines[:-1]
        raw = '\n'.join(lines).strip()

    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, list) else []
    except Exception as exc:
        logger.warning('Failed to parse Gemini email scan output: %s', type(exc).__name__)
        return []
