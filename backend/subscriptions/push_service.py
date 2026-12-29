import json
import logging

from django.conf import settings

from subscriptions.models import PushSubscription

logger = logging.getLogger(__name__)


def send_push_notification(user_id, title: str, body: str, url: str = '/dashboard') -> int:
    """Send web push notification to active subscriptions for user_id, pruning 404/410."""
    subscriptions = list(PushSubscription.objects.filter(user_id=user_id))
    if not subscriptions:
        return 0

    vapid_private = getattr(settings, 'VAPID_PRIVATE_KEY', '')
    if not vapid_private:
        logger.warning('Skipping web push delivery: VAPID_PRIVATE_KEY not configured')
        return 0

    vapid_claims = {'sub': getattr(settings, 'VAPID_MAILTO', 'mailto:admin@houseofsubscriptions.com')}
    payload = json.dumps({'title': title, 'body': body, 'url': url})

    try:
        from pywebpush import WebPushException, webpush
    except ImportError:
        logger.warning('pywebpush is not installed; skipping push delivery')
        return 0

    sent_count = 0
    for sub in subscriptions:
        sub_info = {
            'endpoint': sub.endpoint,
            'keys': {'p256dh': sub.p256dh_key, 'auth': sub.auth_key},
        }
        try:
            webpush(
                subscription_info=sub_info,
                data=payload,
                vapid_private_key=vapid_private,
                vapid_claims=vapid_claims,
                timeout=10,
            )
            sent_count += 1
        except WebPushException as ex:
            if ex.response is not None and ex.response.status_code in (404, 410):
                sub.delete()
            else:
                logger.warning('Web push delivery failed with WebPushException: %s', type(ex).__name__)
        except Exception as exc:
            logger.warning('Web push unexpected failure: %s', type(exc).__name__)

    return sent_count
