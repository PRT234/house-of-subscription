from unittest.mock import Mock
import pytest
from subscriptions.delivery import deliver_once
from subscriptions.models import JobDelivery

@pytest.mark.django_db
def test_duplicate_delivery_is_skipped():
    send = Mock(return_value=1)
    assert deliver_once('reminder',send) == 1
    assert deliver_once('reminder',send) == 0
    assert send.call_count == 1
    assert JobDelivery.objects.get().status == 'sent'

@pytest.mark.django_db
def test_ambiguous_failure_is_not_resent():
    send = Mock(side_effect=TimeoutError())
    with pytest.raises(TimeoutError):
        deliver_once('reminder',send)
    assert deliver_once('reminder',send) == 0
    assert JobDelivery.objects.get().status == 'pending'
