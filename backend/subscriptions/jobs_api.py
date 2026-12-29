import hmac
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.utils import timezone
from ninja import Router, Status

from subscriptions import fx_service
from subscriptions.delivery import deliver_once
from subscriptions.models import KnownService, Subscription, SubscriptionEvent, UserSettings
from subscriptions.push_service import send_push_notification as _send_push
from subscriptions.services import (
    advance_overdue_renewal,
    monthly_cost_decimal,
    net_user_share,
    round_money,
    send_resend_email as _send_email,
)

router = Router(tags=['Jobs'])


def send_resend_email(to, subject, body):
    identity = f'email:{timezone.localdate()}:{to}:{subject}:{body}'
    return deliver_once(identity, lambda: _send_email(to, subject, body))


def send_push_notification(user_id, title, body, url):
    identity = f'push:{timezone.localdate()}:{user_id}:{title}:{body}:{url}'
    return deliver_once(identity, lambda: _send_push(user_id, title, body, url))


@router.post('/run-daily', response={200: dict, 401: dict})
def run_daily_jobs(request):
    auth_header = request.headers.get('Authorization', '')
    expected = f'Bearer {settings.CRON_SECRET_KEY}'
    if not hmac.compare_digest(auth_header, expected):
        return Status(401, {'detail': 'Unauthorized'})

    today = timezone.now().date()
    tasks_summary = []

    # Task 1: Trial reminders (3 days prior)
    target_trial_date = today + timedelta(days=3)
    trial_subs = Subscription.objects.filter(
        is_trial=True,
        trial_end_date=target_trial_date,
        status='trial',
    ).select_related('user')

    trials_notified = 0
    for sub in trial_subs:
        cancel_url = 'https://houseofsubscriptions.com'
        known = KnownService.objects.filter(name__iexact=sub.name).first()
        if known and known.cancel_url:
            cancel_url = known.cancel_url

        subject = f'⏰ Your {sub.name} trial ends in 3 days'
        body = (
            f'Hi {sub.user.display_name},\n\n'
            f'Your free trial for {sub.name} will end in 3 days on {sub.trial_end_date}.\n'
            f'Scheduled recurring charge: {sub.currency} {sub.amount} ({sub.billing_frequency}).\n\n'
            f'If you wish to cancel or manage this trial, visit: {cancel_url}\n\n'
            '— House of Subscriptions'
        )
        if send_resend_email(sub.user.email, subject, body):
            trials_notified += 1

    tasks_summary.append(f'check_trial_reminders: {trials_notified} notified')

    # Task 2: Renewal reminders + 24h Web Push
    renewals_notified = 0
    active_users_settings = UserSettings.objects.filter(notifications_enabled=True).select_related('user')

    for u_set in active_users_settings:
        reminder_days = u_set.reminder_days or 3
        target_renewal = today + timedelta(days=reminder_days)
        user_renewals = Subscription.objects.filter(
            user=u_set.user,
            status='active',
            next_renewal_date=target_renewal,
        )
        for sub in user_renewals:
            subject = f'🔔 {sub.name} renews in {reminder_days} days'
            body = (
                f'Hi {u_set.user.display_name},\n\n'
                f'This is a reminder that your subscription for {sub.name} '
                f'is scheduled for renewal on {sub.next_renewal_date}.\n'
                f'Amount: {sub.currency} {sub.amount} ({sub.billing_frequency}).\n\n'
                '— House of Subscriptions'
            )
            if send_resend_email(u_set.user.email, subject, body):
                renewals_notified += 1

    tasks_summary.append(f'check_renewal_reminders: {renewals_notified} notified')

    target_tomorrow = today + timedelta(days=1)
    tomorrow_renewals = Subscription.objects.filter(
        status='active',
        next_renewal_date=target_tomorrow,
    ).select_related('user')

    push_sent = 0
    for sub in tomorrow_renewals:
        delivered = send_push_notification(
            user_id=sub.user_id,
            title=f'🔔 {sub.name} renews tomorrow',
            body=f'Scheduled payment of {sub.currency} {sub.amount} on {sub.next_renewal_date}.',
            url='/subscriptions',
        )
        push_sent += delivered

    tasks_summary.append(f'push_renewal_notifications: {push_sent} delivered (within 24h)')

    # Task 3: Weekly digest (Sunday)
    weekly_digests_sent = 0
    if today.weekday() == 6:
        seven_days_later = today + timedelta(days=7)
        ninety_days_ago = timezone.now() - timedelta(days=90)

        for u_set in active_users_settings:
            upcoming_7d = list(Subscription.objects.filter(
                user=u_set.user,
                status='active',
                next_renewal_date__gte=today,
                next_renewal_date__lte=seven_days_later,
            ))
            trials_7d = list(Subscription.objects.filter(
                user=u_set.user,
                is_trial=True,
                trial_end_date__gte=today,
                trial_end_date__lte=seven_days_later,
            ))
            needs_review_items = list(Subscription.objects.filter(
                user=u_set.user,
                status='active',
                updated_at__lt=ninety_days_ago,
            ))

            if not upcoming_7d and not trials_7d and not needs_review_items:
                continue

            lines = [f'Hi {u_set.user.display_name},\n\nHere is your House of Subscriptions weekly digest:\n']
            if upcoming_7d:
                lines.append('📅 Renewals in the next 7 days:')
                for s in upcoming_7d:
                    lines.append(f' • {s.name}: {s.currency} {s.amount} on {s.next_renewal_date}')
                lines.append('')
            if trials_7d:
                lines.append('⏰ Trials ending this week:')
                for s in trials_7d:
                    lines.append(f' • {s.name}: ends {s.trial_end_date}')
                lines.append('')
            if needs_review_items:
                lines.append('🔍 Unreviewed Subscriptions (90+ days):')
                for s in needs_review_items:
                    lines.append(f' • {s.name}: {s.currency} {s.amount} ({s.category})')
                lines.append('')

            lines.append('View your full dashboard: https://houseofsubscriptions.com\n— House of Subscriptions')
            subject = f"📊 Your Weekly Subscriptions Digest ({today.strftime('%b %d')})"
            if send_resend_email(u_set.user.email, subject, '\n'.join(lines)):
                weekly_digests_sent += 1

    tasks_summary.append(f'send_weekly_digest: {weekly_digests_sent} sent (Sunday check: {today.weekday() == 6})')

    # Task 4: Monthly report (1st of month)
    monthly_reports_sent = 0
    if today.day == 1:
        thirty_days_ago = timezone.now() - timedelta(days=30)
        for u_set in active_users_settings:
            active_subs = list(Subscription.objects.filter(user=u_set.user, status='active').prefetch_related('shares'))
            if not active_subs:
                continue

            target_curr = u_set.currency or 'INR'
            total_m = Decimal('0.00')
            for s in active_subs:
                share = net_user_share(s)
                converted = fx_service.convert_amount(share, s.currency, target_curr) if s.currency != target_curr else share
                total_m += monthly_cost_decimal(converted, s.billing_frequency)
            total_m = round_money(total_m)

            price_changes = list(SubscriptionEvent.objects.filter(
                user=u_set.user,
                event_type='price_changed',
                created_at__gte=thirty_days_ago,
            ).select_related('subscription'))

            lines = [
                f'Hi {u_set.user.display_name},\n\n'
                f"Your Monthly Subscription Report for {today.strftime('%B %Y')}:\n",
                f'💵 Total Monthly Run-rate: {target_curr} {total_m:.2f}',
                f'📦 Active Services: {len(active_subs)}\n',
            ]
            if price_changes:
                lines.append('📈 Price Changes (Last 30 Days):')
                for ev in price_changes:
                    old_amt = ev.old_value.get('amount') if isinstance(ev.old_value, dict) else 'N/A'
                    new_amt = ev.new_value.get('amount') if isinstance(ev.new_value, dict) else 'N/A'
                    lines.append(f' • {ev.subscription.name}: {old_amt} → {new_amt}')
                lines.append('')

            lines.append('Review and optimize your expenses: https://houseofsubscriptions.com\n— House of Subscriptions')
            subject = f"📑 Monthly Financial Report - {today.strftime('%B %Y')}"
            if send_resend_email(u_set.user.email, subject, '\n'.join(lines)):
                monthly_reports_sent += 1

    tasks_summary.append(f'send_monthly_report: {monthly_reports_sent} sent (Day 1 check: {today.day == 1})')

    # Task 5: Auto-advance passed renewals (Rollover)
    overdue_subs = Subscription.objects.filter(
        status='active',
        next_renewal_date__lt=today,
    ).select_related('user')

    rolled_over_count = 0
    for candidate in overdue_subs:
        with transaction.atomic():
            sub = Subscription.objects.select_for_update().get(pk=candidate.pk)
            if sub.next_renewal_date >= today:
                continue
            old_date = sub.next_renewal_date
            new_date = advance_overdue_renewal(sub.next_renewal_date, sub.billing_frequency, today)
            sub.next_renewal_date = new_date
            sub.save(update_fields=['next_renewal_date'])
            SubscriptionEvent.objects.create(
                subscription=sub,
                user=sub.user,
                event_type='updated',
                field_changed='next_renewal_date',
                old_value={'next_renewal_date': str(old_date)},
                new_value={'next_renewal_date': str(new_date)},
            )
            rolled_over_count += 1
            cache.delete(f'summary_{sub.user_id}')

    tasks_summary.append(f'rollover_overdue_renewals: {rolled_over_count} rolled over')

    return Status(200, {
        'status': 'success',
        'date': str(today),
        'tasks': tasks_summary,
    })
