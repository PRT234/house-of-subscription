"""Validated exchange rates. Missing rates fail explicitly; no guessed conversions."""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import httpx
from django.core.cache import cache
from ninja.errors import HttpError

FRANKFURTER_API = 'https://api.frankfurter.app/latest'

def get_exchange_rates(base_currency='USD'):
    base = base_currency.upper()
    key = f'fx_rates_{base}'
    cached = cache.get(key)
    if cached:
        return cached
    try:
        response = httpx.get(FRANKFURTER_API, params={'from': base}, timeout=5)
        response.raise_for_status()
        data = response.json()
        rates = {k.upper(): Decimal(str(v)) for k, v in data['rates'].items()}
        if not rates or any(not v.is_finite() or v <= 0 for v in rates.values()):
            raise ValueError('Invalid rates')
        rates[base] = Decimal(1)
    except (httpx.HTTPError, ValueError, KeyError, TypeError, InvalidOperation):
        raise HttpError(503, 'Exchange rates are unavailable. Please try again later.')
    cache.set(key, rates, timeout=43200)
    return rates

def convert_amount(amount, from_currency, to_currency):
    amount = Decimal(str(amount or 0))
    src, dst = from_currency.upper(), to_currency.upper()
    if src == dst:
        return amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    rates = get_exchange_rates('USD')
    if src not in rates or dst not in rates:
        raise HttpError(422, 'Currency conversion is unavailable for the selected currency.')
    return (amount / rates[src] * rates[dst]).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
