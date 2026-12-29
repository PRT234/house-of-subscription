from datetime import date
import pytest
from subscriptions.services import get_next_cycle_date, advance_overdue_renewal

@pytest.mark.parametrize('start,frequency,expected', [
(date(2024,1,31),'monthly',date(2024,2,29)),
(date(2024,2,29),'yearly',date(2025,2,28)),
(date(2024,11,30),'quarterly',date(2025,2,28)),
])
def test_calendar_cycles(start, frequency, expected):
    assert get_next_cycle_date(start, frequency) == expected

def test_rollover_is_repeatable():
    today = date(2025,5,10)
    result = advance_overdue_renewal(date(2025,1,10),'monthly',today)
    assert result == date(2025,6,10)
    assert advance_overdue_renewal(result,'monthly',today) == result
