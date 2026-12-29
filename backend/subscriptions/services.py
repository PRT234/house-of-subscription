"""Shared business logic, Decimal money calculations, rate limits, and external adapters."""
import calendar
import json
import logging
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

from cryptography.fernet import Fernet
from django.conf import settings
from django.core.cache import cache
from django.db.models import Prefetch
from django.utils import timezone
import httpx
from ninja.errors import HttpError

logger = logging.getLogger(__name__)

TWO_PLACES = Decimal('0.01')
DUPLICATE_CATEGORIES = ('cloud', 'entertainment', 'ai', 'software', 'music')
CATEGORY_LABELS = {
    'cloud': 'Cloud',
    'entertainment': 'Entertainment',
    'ai': 'AI / ML',
    'software': 'Software',
    'music': 'Music',
}


def round_money(value: Decimal) -> Decimal:
    """Round a Decimal monetary value to 2 decimal places using half-up policy."""
    return Decimal(str(value)).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def monthly_cost_decimal(amount, frequency: str) -> Decimal:
    """Normalize a subscription amount to its monthly Decimal cost."""
    amt = Decimal(str(amount or 0))
    if frequency == 'weekly':
        return amt * Decimal('52') / Decimal('12')
    if frequency == 'quarterly':
        return amt / Decimal('3')
    if frequency == 'yearly':
        return amt / Decimal('12')
    return amt


def annual_cost_decimal(amount, frequency: str) -> Decimal:
    """Normalize a subscription amount to its annualized Decimal cost."""
    amt = Decimal(str(amount or 0))
    if frequency == 'weekly':
        return amt * Decimal('52')
    if frequency == 'quarterly':
        return amt * Decimal('4')
    if frequency == 'yearly':
        return amt
    return amt * Decimal('12')


def monthly_cost(amount: float, frequency: str) -> float:
    return float(monthly_cost_decimal(amount, frequency))


def annual_cost(amount: float, frequency: str) -> float:
    return float(annual_cost_decimal(amount, frequency))


def net_user_share(sub) -> Decimal:
    """Return the user's net payable share after deducting all split shares."""
    shares_list = list(sub.shares.all()) if hasattr(sub, 'shares') else []
    shares_sum = sum((sh.share_amount for sh in shares_list), Decimal('0.00'))
    return max(Decimal('0.00'), Decimal(str(sub.amount)) - shares_sum)


def check_rate_limit(scope: str, identifier: str, limit: int, window_seconds: int) -> None:
    """Enforce a cache-backed fixed-window rate limit when enabled."""
    if not getattr(settings, 'RATE_LIMIT_ENABLED', True):
        return
    cache_key = f'ratelimit:{scope}:{identifier}'
    current = cache.get(cache_key)
    if current is None:
        cache.set(cache_key, 1, timeout=window_seconds)
        return
    if int(current) >= limit:
        raise HttpError(429, 'Too many requests. Please try again later.')
    try:
        cache.incr(cache_key)
    except ValueError:
        cache.set(cache_key, int(current) + 1, timeout=window_seconds)


def send_resend_email(to_email: str, subject: str, text_content: str) -> bool:
    """Send transactional notification email via Resend API using httpx."""
    api_key = getattr(settings, 'RESEND_API_KEY', '')
    if not api_key:
        if getattr(settings, 'DEBUG', False) or getattr(settings, 'TESTING', False):
            logger.info('Resend disabled in dev/test; skipped email delivery for subject=%s', subject)
            return True
        logger.warning('Resend email skipped: RESEND_API_KEY is not configured')
        return False

    try:
        res = httpx.post(
            'https://api.resend.com/emails',
            headers={
                'Authorization': f'Bearer {api_key}',
                'Content-Type': 'application/json',
            },
            json={
                'from': 'House of Subscriptions <onboarding@resend.dev>',
                'to': [to_email],
                'subject': subject,
                'text': text_content,
            },
            timeout=10.0,
        )
        if res.status_code not in (200, 201):
            logger.warning('Resend API returned HTTP %s', res.status_code)
            return False
        return True
    except httpx.HTTPError as exc:
        logger.warning('Resend HTTP error: %s', type(exc).__name__)
        return False


def get_fernet() -> Fernet:
    """Return a Fernet instance using ENCRYPTION_KEY, refusing fallback keys outside DEBUG."""
    fernet_key = getattr(settings, 'ENCRYPTION_KEY', '')
    if isinstance(fernet_key, str):
        fernet_key = fernet_key.strip().encode()
    if not fernet_key:
        if getattr(settings, 'DEBUG', False):
            fernet_key = b'7s3CyS22w-RR-tcVTtbahdeDigISTBvLfWVzhh_bEgk='
        else:
            raise ValueError('ENCRYPTION_KEY must be configured in environment.')
    return Fernet(fernet_key)


def get_next_cycle_date(d: date, frequency: str) -> date:
    """Calculate the next calendar date for a billing frequency handling leap years and month ends."""
    if frequency == 'weekly':
        return d + timedelta(days=7)
    if frequency == 'monthly':
        year = d.year + (d.month // 12)
        month = (d.month % 12) + 1
        max_day = calendar.monthrange(year, month)[1]
        return date(year, month, min(d.day, max_day))
    if frequency == 'quarterly':
        month_offset = d.month + 3
        year = d.year + ((month_offset - 1) // 12)
        month = ((month_offset - 1) % 12) + 1
        max_day = calendar.monthrange(year, month)[1]
        return date(year, month, min(d.day, max_day))
    if frequency == 'yearly':
        year = d.year + 1
        max_day = calendar.monthrange(year, d.month)[1]
        return date(year, d.month, min(d.day, max_day))
    return d + timedelta(days=30)


def advance_overdue_renewal(current_renewal: date, frequency: str, today: date) -> date:
    """Advance a passed renewal date cycle-by-cycle until it is strictly in the future."""
    target = current_renewal
    while target <= today:
        target = get_next_cycle_date(target, frequency)
    return target


def get_ai_quota_settings(user):
    """Fetch or create UserSettings, resetting the monthly AI import counter on month rollover."""
    from subscriptions.models import UserSettings
    user_settings, _ = UserSettings.objects.get_or_create(user=user)
    now = timezone.now()
    needs_reset = (
        user_settings.ai_imports_reset_at is None
        or user_settings.ai_imports_reset_at.year != now.year
        or user_settings.ai_imports_reset_at.month != now.month
    )
    if needs_reset:
        user_settings.ai_imports_used = 0
        user_settings.ai_imports_reset_at = now
        user_settings.save(update_fields=['ai_imports_used', 'ai_imports_reset_at'])
    return user_settings


def build_summary_response(user):
    """Compute and cache the user's financial summary reconciled in their target currency."""
    from subscriptions import fx_service
    from subscriptions.models import Subscription
    from subscriptions.schemas import CategorySummary, SummaryResponse, UpcomingItem

    cache_key = f'summary_{user.id}'
    cached = cache.get(cache_key)
    if cached:
        return cached

    active_subs = list(
        Subscription.objects.filter(user=user, status='active')
        .prefetch_related('shares')
    )

    today = timezone.now().date()
    week_later = today + timedelta(days=7)
    month_later = today + timedelta(days=30)

    user_settings = get_ai_quota_settings(user)
    target_currency = user_settings.currency or 'INR'

    m_total = Decimal('0.00')
    y_projected = Decimal('0.00')
    cat_map: dict[str, dict] = {}

    for sub in active_subs:
        share = net_user_share(sub)
        converted_share = fx_service.convert_amount(share, sub.currency, target_currency)
        monthly_val = monthly_cost_decimal(converted_share, sub.billing_frequency)
        annual_val = annual_cost_decimal(converted_share, sub.billing_frequency)
        m_total += monthly_val
        y_projected += annual_val

        cat = sub.category
        if cat not in cat_map:
            cat_map[cat] = {'category': cat, 'total_monthly': Decimal('0.00'), 'count': 0}
        cat_map[cat]['total_monthly'] += monthly_val
        cat_map[cat]['count'] += 1

    by_category = [
        CategorySummary(
            category=v['category'],
            total_monthly=float(round_money(v['total_monthly'])),
            count=v['count'],
        )
        for v in cat_map.values()
    ]
    by_category.sort(key=lambda x: x.total_monthly, reverse=True)

    future_subs = sorted((s for s in active_subs if s.next_renewal_date >= today), key=lambda s: s.next_renewal_date)
    upcoming = [
        UpcomingItem(
            id=s.id,
            name=s.name,
            amount=net_user_share(s),
            currency=s.currency,
            next_renewal_date=s.next_renewal_date,
            category=s.category,
            days_until=(s.next_renewal_date - today).days,
        )
        for s in future_subs[:5]
    ]

    result = SummaryResponse(
        monthly_total=float(round_money(m_total)),
        yearly_projected=float(round_money(y_projected)),
        currency=target_currency,
        active_count=len(active_subs),
        categories_count=len({s.category for s in active_subs}),
        upcoming=upcoming,
        by_category=by_category,
        due_this_week=sum(1 for s in active_subs if today <= s.next_renewal_date <= week_later),
        due_this_month=sum(1 for s in active_subs if today <= s.next_renewal_date <= month_later),
    )
    cache.set(cache_key, result.model_dump(), timeout=120)
    return result


def build_duplicates_response(user):
    """Detect overlapping active subscriptions across redundant categories."""
    from subscriptions.models import Subscription
    from subscriptions.schemas import DuplicateCategoryGroup, DuplicateSubItem

    active_subs = Subscription.objects.filter(
        user=user,
        status='active',
        category__in=DUPLICATE_CATEGORIES,
    ).order_by('category', 'name')

    grouped: dict[str, list] = {}
    for sub in active_subs:
        grouped.setdefault(sub.category, []).append(sub)

    results = []
    for cat, subs in grouped.items():
        if len(subs) >= 2:
            combined = sum((monthly_cost_decimal(s.amount, s.billing_frequency) for s in subs), Decimal('0.00'))
            results.append(
                DuplicateCategoryGroup(
                    category=cat,
                    category_label=CATEGORY_LABELS.get(cat, cat.title()),
                    count=len(subs),
                    subscriptions=[
                        DuplicateSubItem(id=s.id, name=s.name, amount=s.amount, currency=s.currency)
                        for s in subs
                    ],
                    combined_monthly=float(round_money(combined)),
                )
            )
    return results


def build_health_score_response(user):
    """Calculate the 0-100 subscription portfolio health score and recommendations."""
    from subscriptions.models import Subscription, SubscriptionEvent
    from subscriptions.schemas import HealthScoreBreakdown, HealthScoreResponse

    today = timezone.now().date()
    ninety_days_ago = timezone.now() - timedelta(days=90)
    six_months_ago = timezone.now() - timedelta(days=180)

    active_subs = list(Subscription.objects.filter(user=user, status='active'))
    total_active = len(active_subs)
    action_items: list[str] = []

    stale_subs = [s for s in active_subs if s.updated_at < ninety_days_ago]
    stale_penalty = 0
    if total_active > 0:
        stale_penalty = min(35, int(round((len(stale_subs) / total_active) * 35)))
        if stale_subs:
            names = ', '.join(s.name for s in stale_subs[:3])
            more = f' and {len(stale_subs) - 3} more' if len(stale_subs) > 3 else ''
            action_items.append(f'You have {len(stale_subs)} subscription(s) unreviewed for >90 days ({names}{more}).')

    cat_counts: dict[str, list[str]] = {}
    for s in active_subs:
        if s.category in DUPLICATE_CATEGORIES:
            cat_counts.setdefault(s.category, []).append(s.name)
    duplicate_groups = {c: names for c, names in cat_counts.items() if len(names) >= 2}
    redundancy_penalty = min(30, len(duplicate_groups) * 10)
    for c, names in duplicate_groups.items():
        action_items.append(f'Overlapping subscriptions in {c.title()} ({len(names)} services: {", ".join(names[:3])}).')

    expiring_trials = list(
        Subscription.objects.filter(
            user=user,
            is_trial=True,
            trial_end_date__gte=today,
            trial_end_date__lte=today + timedelta(days=5),
        )
    )
    trial_penalty = min(20, len(expiring_trials) * 10)
    for t in expiring_trials:
        days_left = (t.trial_end_date - today).days
        action_items.append(f"Free trial for '{t.name}' ends in {days_left} day(s) on {t.trial_end_date}.")

    recent_hikes = list(
        SubscriptionEvent.objects.filter(
            user=user,
            event_type='price_changed',
            created_at__gte=six_months_ago,
        ).select_related('subscription')
    )
    unreviewed_hikes = [
        h for h in recent_hikes if h.subscription.status == 'active' and h.subscription.updated_at <= h.created_at
    ]
    creep_penalty = min(15, len(unreviewed_hikes) * 5)
    for h in unreviewed_hikes[:3]:
        old_val = h.old_value.get('amount') if isinstance(h.old_value, dict) else 'N/A'
        new_val = h.new_value.get('amount') if isinstance(h.new_value, dict) else 'N/A'
        action_items.append(f'Recent price increase for {h.subscription.name}: {old_val} -> {new_val}.')

    score = max(0, min(100, 100 - (stale_penalty + redundancy_penalty + trial_penalty + creep_penalty)))
    if score >= 90:
        grade = 'Excellent'
    elif score >= 75:
        grade = 'Good'
    elif score >= 50:
        grade = 'Fair'
    else:
        grade = 'Needs Attention'

    if not action_items:
        action_items.append('Your subscription portfolio is well-optimized! No urgent actions needed.')

    return HealthScoreResponse(
        score=score,
        grade=grade,
        breakdown=HealthScoreBreakdown(
            stale_penalty=stale_penalty,
            redundancy_penalty=redundancy_penalty,
            trial_penalty=trial_penalty,
            creep_penalty=creep_penalty,
        ),
        action_items=action_items,
    )


def search_user_subscriptions(user, query: str) -> list:
    """Search user subscriptions via Gemini when configured, falling back to keyword matching."""
    import google.generativeai as genai
    from subscriptions.models import Subscription, SubscriptionEvent

    cleaned_query = (query or '').strip()
    price_events_qs = SubscriptionEvent.objects.filter(event_type='price_changed').order_by('-created_at')
    all_subs = list(
        Subscription.objects.filter(user=user).prefetch_related(
            Prefetch('events', queryset=price_events_qs, to_attr='price_events'),
            'shares',
        )
    )
    if not all_subs or not cleaned_query:
        return all_subs

    user_settings = get_ai_quota_settings(user)
    api_key = None
    if user_settings.gemini_api_key_encrypted:
        try:
            api_key = get_fernet().decrypt(user_settings.gemini_api_key_encrypted.encode()).decode()
        except Exception:
            api_key = None
    if not api_key:
        api_key = getattr(settings, 'GEMINI_API_KEY', '')

    matched_ids: set[str] = set()
    used_gemini = False
    if api_key:
        subs_context = [
            {
                'id': str(s.id),
                'name': s.name,
                'category': s.category,
                'amount': float(s.amount),
                'currency': s.currency,
                'billing_frequency': s.billing_frequency,
                'status': s.status,
            }
            for s in all_subs
        ]
        prompt = (
            f'Given these subscriptions: {json.dumps(subs_context)}.\n'
            f"The user searched: '{cleaned_query}'.\n"
            'Return ONLY a JSON array of matching subscription IDs. Example: ["uuid1", "uuid2"]\n'
            'Return an empty array [] if no subscriptions match the search intent.'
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

            parsed = json.loads(raw_output)
            if isinstance(parsed, list):
                matched_ids = {str(item) for item in parsed}
                used_gemini = True
        except Exception as exc:
            logger.warning('Gemini search fallback triggered: %s', type(exc).__name__)
            used_gemini = False

    if not used_gemini:
        q_lower = cleaned_query.lower()
        terms = q_lower.split()
        for s in all_subs:
            tags_str = ' '.join(s.tags or []).lower()
            combined = f'{s.name} {s.category} {s.status} {s.billing_frequency} {s.notes or ""} {tags_str}'.lower()
            if q_lower in combined or (terms and all(term in combined for term in terms)):
                matched_ids.add(str(s.id))

    return [s for s in all_subs if str(s.id) in matched_ids]
