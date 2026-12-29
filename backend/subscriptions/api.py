import uuid
from datetime import timedelta
from decimal import Decimal
from typing import List, Optional

from django.core.cache import cache
from django.db import transaction
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404
from django.utils import timezone
from ninja import Router, Status
from ninja.errors import HttpError

from accounts.authentication import JWTAuth
from subscriptions.models import KnownService, Subscription, SubscriptionEvent, SubscriptionShare
from subscriptions.schemas import (
    DuplicateCategoryGroup,
    HealthScoreResponse,
    MessageResponse,
    SearchRequest,
    SubscriptionCreate,
    SubscriptionOut,
    SubscriptionShareIn,
    SubscriptionShareOut,
    SubscriptionUpdate,
    SummaryResponse,
)
from subscriptions.services import (
    build_duplicates_response,
    build_health_score_response,
    build_summary_response,
    check_rate_limit,
    net_user_share,
    search_user_subscriptions,
)

router = Router(tags=['Subscriptions'], auth=JWTAuth())


def _to_subscription_out(sub: Subscription) -> SubscriptionOut:
    ninety_days_ago = timezone.now() - timedelta(days=90)
    needs_rev = (sub.status == 'active') and (sub.updated_at < ninety_days_ago)

    previous_amount = None
    price_increased = False
    price_delta = None

    if hasattr(sub, 'price_events'):
        pe = sub.price_events[0] if sub.price_events else None
    else:
        pe = sub.events.filter(event_type='price_changed').order_by('-created_at').first()

    if pe and pe.old_value:
        val = pe.old_value.get('amount') if isinstance(pe.old_value, dict) else pe.old_value
        if val is not None:
            try:
                prev_amt = Decimal(str(val))
                if sub.amount > prev_amt:
                    price_increased = True
                    price_delta = sub.amount - prev_amt
                    previous_amount = prev_amt
                elif sub.amount < prev_amt:
                    previous_amount = prev_amt
                    price_delta = sub.amount - prev_amt
            except Exception:
                pass

    shares_list = list(sub.shares.all()) if hasattr(sub, 'shares') else []
    your_share = net_user_share(sub)

    return SubscriptionOut(
        id=sub.id,
        name=sub.name,
        amount=sub.amount,
        currency=sub.currency,
        billing_frequency=sub.billing_frequency,
        next_renewal_date=sub.next_renewal_date,
        category=sub.category,
        status=sub.status,
        is_trial=sub.is_trial,
        trial_end_date=sub.trial_end_date,
        payment_method=sub.payment_method,
        notes=sub.notes,
        tags=sub.tags or [],
        needs_review=needs_rev,
        previous_amount=previous_amount,
        price_increased=price_increased,
        price_delta=price_delta,
        shares=[
            SubscriptionShareOut(
                id=sh.id,
                shared_with_name=sh.shared_with_name,
                share_amount=sh.share_amount,
                created_at=sh.created_at,
            )
            for sh in shares_list
        ],
        your_share=your_share,
        created_at=sub.created_at,
        updated_at=sub.updated_at,
    )


@router.get('/', response=List[SubscriptionOut])
def list_subscriptions(
    request,
    status: Optional[str] = None,
    category: Optional[str] = None,
    search: Optional[str] = None,
):
    price_events_qs = SubscriptionEvent.objects.filter(
        event_type='price_changed'
    ).order_by('-created_at')

    qs = Subscription.objects.filter(user=request.auth).prefetch_related(
        Prefetch('events', queryset=price_events_qs, to_attr='price_events'),
        'shares',
    )
    if status:
        qs = qs.filter(status=status)
    if category:
        qs = qs.filter(category=category)
    if search:
        qs = qs.filter(name__icontains=search)

    return [_to_subscription_out(sub) for sub in qs]


@router.post('/', response=SubscriptionOut)
def create_subscription(request, data: SubscriptionCreate):
    if data.shares:
        total_shares = sum((s.share_amount for s in data.shares), Decimal('0'))
        if total_shares > data.amount:
            raise HttpError(400, f'Total split amounts ({total_shares}) cannot exceed subscription amount ({data.amount})')

    with transaction.atomic():
        sub = Subscription.objects.create(
            user=request.auth,
            name=data.name,
            amount=data.amount,
            currency=data.currency.upper(),
            billing_frequency=data.billing_frequency,
            next_renewal_date=data.next_renewal_date,
            category=data.category,
            status=data.status,
            is_trial=data.is_trial,
            trial_end_date=data.trial_end_date,
            payment_method=data.payment_method,
            notes=data.notes,
            tags=data.tags or [],
        )

        if data.shares:
            for s in data.shares:
                SubscriptionShare.objects.create(
                    subscription=sub,
                    shared_with_name=s.shared_with_name,
                    share_amount=s.share_amount,
                )

        SubscriptionEvent.objects.create(
            subscription=sub,
            user=request.auth,
            event_type='created',
            new_value={
                'id': str(sub.id),
                'name': sub.name,
                'amount': str(sub.amount),
                'currency': sub.currency,
                'billing_frequency': sub.billing_frequency,
                'next_renewal_date': str(sub.next_renewal_date),
                'category': sub.category,
                'status': sub.status,
            },
        )

    cache.delete(f'summary_{request.auth.id}')
    return _to_subscription_out(sub)


@router.get('/summary', response=SummaryResponse)
def get_summary(request):
    return build_summary_response(request.auth)


@router.get('/known-services', response=List[dict])
def list_known_services(request):
    """Return catalog of known subscription services."""
    services = KnownService.objects.all().order_by('name')
    return [
        {
            'id': s.id,
            'name': s.name,
            'category': s.category,
            'logo_url': s.logo_url,
            'default_cost': float(s.default_cost) if s.default_cost is not None else None,
            'currency': s.currency,
            'cancel_url': s.cancel_url,
            'cancel_steps': s.cancel_steps,
            'aliases': s.aliases,
        }
        for s in services
    ]


@router.get('/duplicates', response=List[DuplicateCategoryGroup])
def get_duplicates(request):
    """Detect potential duplicate or redundant subscriptions in common categories."""
    return build_duplicates_response(request.auth)


@router.get('/health-score', response=HealthScoreResponse)
def get_health_score(request):
    """Calculate 0-100 subscription financial health score."""
    return build_health_score_response(request.auth)


@router.post('/search', response=List[SubscriptionOut])
def search_subscriptions(request, data: SearchRequest):
    """Natural-language subscription search powered by Gemini with keyword fallback."""
    check_rate_limit('subs:search', str(request.auth.id), limit=30, window_seconds=60)
    matched_subs = search_user_subscriptions(request.auth, data.query)
    return [_to_subscription_out(s) for s in matched_subs]


@router.get('/{sub_id}', response=SubscriptionOut)
def get_subscription(request, sub_id: uuid.UUID):
    sub = get_object_or_404(Subscription, id=sub_id, user=request.auth)
    return _to_subscription_out(sub)


@router.put('/{sub_id}', response=SubscriptionOut)
def update_subscription(request, sub_id: uuid.UUID, data: SubscriptionUpdate):
    sub = get_object_or_404(Subscription, id=sub_id, user=request.auth)

    if data.amount is not None:
        current_shares_sum = sum((s.share_amount for s in sub.shares.all()), Decimal('0'))
        if data.amount < current_shares_sum:
            raise HttpError(400, f'New amount ({data.amount}) cannot be less than total active splits ({current_shares_sum})')

    if data.amount is not None and data.amount != sub.amount:
        SubscriptionEvent.objects.create(
            subscription=sub,
            user=request.auth,
            event_type='price_changed',
            field_changed='amount',
            old_value={'amount': str(sub.amount)},
            new_value={'amount': str(data.amount)},
        )
        sub.amount = data.amount

    if data.status is not None and data.status != sub.status:
        event_map = {
            'cancelled': 'cancelled',
            'paused': 'paused',
            'active': 'reactivated' if sub.status == 'cancelled' else 'updated',
        }
        event_type = event_map.get(data.status, 'updated')
        SubscriptionEvent.objects.create(
            subscription=sub,
            user=request.auth,
            event_type=event_type,
            field_changed='status',
            old_value={'status': sub.status},
            new_value={'status': data.status},
        )
        sub.status = data.status

    fields_to_check = [
        'name', 'currency', 'billing_frequency', 'next_renewal_date',
        'category', 'is_trial', 'trial_end_date', 'payment_method', 'notes', 'tags',
    ]

    for field in fields_to_check:
        new_val = getattr(data, field)
        if new_val is not None:
            if field == 'currency':
                new_val = new_val.upper()
            old_val = getattr(sub, field)
            if old_val != new_val:
                SubscriptionEvent.objects.create(
                    subscription=sub,
                    user=request.auth,
                    event_type='updated',
                    field_changed=field,
                    old_value={field: str(old_val)},
                    new_value={field: str(new_val)},
                )
                setattr(sub, field, new_val)

    sub.save()
    cache.delete(f'summary_{request.auth.id}')
    return _to_subscription_out(sub)


@router.delete('/{sub_id}', response=MessageResponse)
def delete_subscription(request, sub_id: uuid.UUID):
    sub = get_object_or_404(Subscription, id=sub_id, user=request.auth)
    old_status = sub.status
    sub.status = 'cancelled'
    sub.save()

    SubscriptionEvent.objects.create(
        subscription=sub,
        user=request.auth,
        event_type='cancelled',
        field_changed='status',
        old_value={'status': old_status},
        new_value={'status': 'cancelled'},
    )

    cache.delete(f'summary_{request.auth.id}')
    return {'message': 'Subscription cancelled'}


@router.post('/{sub_id}/review', response=SubscriptionOut)
def mark_reviewed(request, sub_id: uuid.UUID):
    """Mark a subscription as reviewed, refreshing its updated_at timestamp."""
    sub = get_object_or_404(Subscription, id=sub_id, user=request.auth)
    sub.updated_at = timezone.now()
    sub.save(update_fields=['updated_at'])
    return _to_subscription_out(sub)


@router.post('/{sub_id}/shares', response={200: SubscriptionShareOut, 400: dict})
def create_subscription_share(request, sub_id: uuid.UUID, data: SubscriptionShareIn):
    """Create a subscription share, verifying the sum of shares does not exceed subscription amount."""
    sub = get_object_or_404(Subscription, id=sub_id, user=request.auth)
    current_shares_sum = sum((s.share_amount for s in sub.shares.all()), Decimal('0'))
    if current_shares_sum + data.share_amount > sub.amount:
        return Status(400, {
            'detail': f'Total split amounts ({current_shares_sum + data.share_amount}) cannot exceed subscription amount ({sub.amount})',
        })

    share = SubscriptionShare.objects.create(
        subscription=sub,
        shared_with_name=data.shared_with_name,
        share_amount=data.share_amount,
    )
    cache.delete(f'summary_{request.auth.id}')
    return Status(200, share)


@router.get('/{sub_id}/shares', response=List[SubscriptionShareOut])
def list_subscription_shares(request, sub_id: uuid.UUID):
    """List all shares for a subscription."""
    sub = get_object_or_404(Subscription, id=sub_id, user=request.auth)
    return list(sub.shares.all())


@router.delete('/{sub_id}/shares/{share_id}', response={200: MessageResponse, 404: dict})
def delete_subscription_share(request, sub_id: uuid.UUID, share_id: uuid.UUID):
    """Delete a subscription share."""
    sub = get_object_or_404(Subscription, id=sub_id, user=request.auth)
    share = get_object_or_404(SubscriptionShare, id=share_id, subscription=sub)
    share.delete()
    cache.delete(f'summary_{request.auth.id}')
    return Status(200, {'message': 'Share deleted'})
