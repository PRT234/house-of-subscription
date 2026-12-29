"""Claim deliveries before sending. Ambiguous pending sends require operator review."""
import hashlib
from django.utils import timezone
from subscriptions.models import JobDelivery

def deliver_once(identity, send):
    key = hashlib.sha256(identity.encode()).hexdigest()
    delivery, created = JobDelivery.objects.get_or_create(key=key)
    if not created:
        return 0
    # A crash or ambiguous network failure stays pending to prevent duplicates.
    result = send()
    delivery.status = 'sent' if result else 'failed'
    delivery.completed_at = timezone.now()
    delivery.save(update_fields=['status', 'completed_at'])
    return result
