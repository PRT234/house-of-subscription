from decimal import Decimal
from unittest.mock import Mock
import httpx
import pytest
from ninja.errors import HttpError
from subscriptions.fx_service import convert_amount, get_exchange_rates

def test_conversion_and_cache(monkeypatch):
    response = Mock()
    response.json.return_value = {'rates': {'INR': 80, 'EUR': 0.8}}
    get = Mock(return_value=response)
    monkeypatch.setattr('subscriptions.fx_service.httpx.get',get)
    assert convert_amount(10,'USD','INR') == Decimal('800.00')
    assert convert_amount(80,'INR','EUR') == Decimal('0.80')
    assert get.call_count == 1

def test_no_guessed_rates(monkeypatch):
    monkeypatch.setattr('subscriptions.fx_service.get_exchange_rates',lambda base: {'USD':Decimal(1)})
    with pytest.raises(HttpError) as error:
        convert_amount(10,'USD','ZZZ')
    assert error.value.status_code == 422

def test_outage_is_explicit(monkeypatch):
    monkeypatch.setattr('subscriptions.fx_service.httpx.get',Mock(side_effect=httpx.ConnectError('offline')))
    with pytest.raises(HttpError) as error:
        get_exchange_rates()
    assert error.value.status_code == 503
