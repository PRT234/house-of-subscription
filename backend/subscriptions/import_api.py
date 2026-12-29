import csv
import json
import logging
from decimal import Decimal
from typing import List

from django.conf import settings
from django.http import HttpResponse
from django.utils import timezone
from ninja import File, Router, Schema, Status, UploadedFile
try:
    import pymupdf as fitz
except ImportError:
    import fitz
import google.generativeai as genai

from accounts.authentication import JWTAuth
from subscriptions import fx_service
from subscriptions.models import Subscription, UserSettings
from subscriptions.pdf_export import generate_subscriptions_pdf
from subscriptions.services import (
    annual_cost_decimal,
    check_rate_limit,
    get_ai_quota_settings,
    get_fernet,
    monthly_cost_decimal,
    net_user_share,
    round_money,
)

logger = logging.getLogger(__name__)
router = Router(tags=['Import'], auth=JWTAuth())


class ExtractedSubscription(Schema):
    merchant: str
    amount: float
    currency: str = 'INR'
    date: str
    frequency_guess: str = 'monthly'


@router.post('/statement', response={200: List[ExtractedSubscription], 400: dict, 429: dict, 500: dict})
def import_statement(request, file: UploadedFile = File(...)):
    check_rate_limit('import:statement', str(request.auth.id), limit=15, window_seconds=300)
    if file.size > 5 * 1024 * 1024:
        return Status(400, {'detail': 'File must be no larger than 5 MB.'})
    filename = (file.name or '').lower()
    if not filename.endswith(('.pdf', '.csv', '.txt')):
        return Status(400, {'detail': 'Upload a PDF, CSV, or text statement.'})

    try:
        content = file.read()
        if filename.endswith('.pdf'):
            doc = fitz.open(stream=content, filetype='pdf')
            statement_text = '\n'.join(page.get_text() for page in doc)
        else:
            statement_text = content.decode('utf-8', errors='ignore')
    except Exception as exc:
        logger.warning('Statement parse failure (%s): %s', filename.rsplit('.', 1)[-1], type(exc).__name__)
        return Status(400, {'detail': 'Could not parse uploaded file.'})

    if not statement_text.strip():
        return Status(400, {'detail': 'The uploaded statement appears to be empty or contains no readable text.'})

    user_settings = get_ai_quota_settings(request.auth)
    api_key = None

    if user_settings.gemini_api_key_encrypted:
        try:
            api_key = get_fernet().decrypt(user_settings.gemini_api_key_encrypted.encode()).decode()
        except Exception as exc:
            logger.warning('Failed to decrypt user Gemini key: %s', type(exc).__name__)
            return Status(400, {'detail': 'Stored Gemini API key could not be decrypted. Please re-save it in Settings.'})
    else:
        api_key = getattr(settings, 'GEMINI_API_KEY', '')
        if user_settings.ai_imports_used >= 10:
            return Status(429, {
                'detail': 'Free platform AI statement imports limit (10) reached. Please configure your own Gemini API key in Settings.',
            })

    if not api_key:
        return Status(400, {
            'detail': 'Gemini API key is not configured. Please add your personal Gemini API key under Settings -> AI Import Key.',
        })

    if not user_settings.gemini_api_key_encrypted:
        user_settings.ai_imports_used += 1
        user_settings.save(update_fields=['ai_imports_used'])

    prompt = (
        'You are a financial data extractor. Given raw bank/credit-card statement text, '
        'identify recurring subscription-like charges (e.g. Netflix, Spotify, AWS, gym memberships, SaaS tools). '
        'Return ONLY a JSON array, no markdown, no explanation, in this exact shape: '
        '[{"merchant": string, "amount": number, "currency": string, "date": "YYYY-MM-DD", "frequency_guess": "weekly"|"monthly"|"quarterly"|"yearly"|"unknown"}]. '
        'Only include charges that look recurring. If none found, return [].\n\n'
        f'Statement text:\n{statement_text[:35000]}'
    )

    try:
        genai.configure(api_key=api_key)
        try:
            response = genai.GenerativeModel('gemini-2.0-flash').generate_content(prompt)
        except Exception:
            response = genai.GenerativeModel('gemini-1.5-flash').generate_content(prompt)

        raw_output = (response.text or '').strip()
        if raw_output.startswith('```'):
            lines = raw_output.splitlines()
            if lines and lines[0].startswith('```'):
                lines = lines[1:]
            if lines and lines[-1].startswith('```'):
                lines = lines[:-1]
            raw_output = '\n'.join(lines).strip()

        parsed_data = json.loads(raw_output)
        if not isinstance(parsed_data, list):
            return Status(200, [])

        cleaned_items = []
        for item in parsed_data:
            if isinstance(item, dict) and 'merchant' in item and 'amount' in item:
                cleaned_items.append({
                    'merchant': str(item.get('merchant', 'Unknown Service')),
                    'amount': float(item.get('amount', 0)),
                    'currency': str(item.get('currency', 'INR')),
                    'date': str(item.get('date', '')),
                    'frequency_guess': str(item.get('frequency_guess', 'monthly')),
                })

        return Status(200, cleaned_items)
    except Exception as exc:
        logger.warning('AI statement extraction failed: %s', type(exc).__name__)
        return Status(500, {'detail': 'AI extraction failed. Please try again later.'})


@router.get('/export-csv')
def export_csv(request):
    subs = Subscription.objects.filter(user=request.auth).order_by('name')

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="subscriptions.csv"'

    writer = csv.writer(response)
    writer.writerow(['Name', 'Amount', 'Currency', 'Billing Frequency', 'Next Renewal Date', 'Category', 'Status'])

    for sub in subs:
        writer.writerow([
            sub.name,
            sub.amount,
            sub.currency,
            sub.billing_frequency,
            sub.next_renewal_date,
            sub.category,
            sub.status,
        ])

    return response


@router.get('/export-pdf')
def export_pdf(request):
    """Generate and download a formatted PDF financial statement of subscriptions."""
    user_settings, _ = UserSettings.objects.get_or_create(user=request.auth)
    curr = user_settings.currency or 'INR'

    subs = list(
        Subscription.objects.filter(user=request.auth)
        .prefetch_related('shares')
        .order_by('name')
    )

    for s in subs:
        s.your_share = net_user_share(s)

    active_subs = [s for s in subs if s.status == 'active']
    m_total = sum(
        (monthly_cost_decimal(fx_service.convert_amount(s.your_share, s.currency, curr), s.billing_frequency) for s in active_subs),
        Decimal('0.00'),
    )
    y_projected = sum(
        (annual_cost_decimal(fx_service.convert_amount(s.your_share, s.currency, curr), s.billing_frequency) for s in active_subs),
        Decimal('0.00'),
    )

    summary_data = {
        'date': timezone.now().strftime('%Y-%m-%d'),
        'currency': curr,
        'monthly_total': float(round_money(m_total)),
        'yearly_projected': float(round_money(y_projected)),
        'active_count': len(active_subs),
        'categories_count': len({s.category for s in active_subs}),
    }

    pdf_stream = generate_subscriptions_pdf(request.auth, subs, summary_data)

    response = HttpResponse(pdf_stream.getvalue(), content_type='application/pdf')
    filename = f"house_of_subscriptions_{timezone.now().strftime('%Y%m%d')}.pdf"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response
