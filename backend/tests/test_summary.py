from datetime import date
from decimal import Decimal
from types import SimpleNamespace
import pytest
from accounts.models import User
from subscriptions.models import Subscription, UserSettings
from subscriptions.api import get_summary

@pytest.mark.django_db
def test_category_total_matches_conversion(monkeypatch):
    user = User.objects.create(username='owner',email='owner@example.test')
    UserSettings.objects.create(user=user,currency='INR')
    Subscription.objects.create(user=user,name='Example',amount=Decimal('10'),currency='USD',billing_frequency='monthly',next_renewal_date=date(2030,1,1),category='software',status='active')
    monkeypatch.setattr('subscriptions.fx_service.convert_amount',lambda amount,src,dst: amount*Decimal('80'))
    result = get_summary(SimpleNamespace(auth=user))
    data = result.model_dump()
    categories = data.get('by_category',data.get('categories',[]))
    assert categories, data
    assert sum(float(c['total_monthly']) for c in categories) == 800
