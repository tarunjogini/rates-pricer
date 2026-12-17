from __future__ import annotations

from datetime import datetime, timedelta, timezone

from rates_pricer import CurveMonitor, MarketQuote, YieldCurve


def test_monitor_flags_stale_and_out_of_range_quotes() -> None:
    now = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc)
    quotes = [
        MarketQuote(tenor=2.0, zero_rate=0.04, timestamp=now - timedelta(minutes=2)),
        MarketQuote(tenor=5.0, zero_rate=0.04, timestamp=now - timedelta(minutes=20)),
        MarketQuote(tenor=10.0, zero_rate=0.40, timestamp=now - timedelta(minutes=1)),
        MarketQuote(tenor=30.0, zero_rate=float("nan"), timestamp=now - timedelta(minutes=1)),
    ]
    monitor = CurveMonitor(max_staleness_seconds=900.0)
    codes = {a.code for a in monitor.check_quotes(quotes, as_of=now)}
    assert codes == {"STALE_QUOTE", "OUT_OF_RANGE_QUOTE", "NON_FINITE_QUOTE"}


def test_monitor_flags_large_sod_move() -> None:
    sod = YieldCurve(tenors=(2.0, 5.0), zero_rates=(0.0400, 0.0400))
    live = YieldCurve(tenors=(2.0, 5.0), zero_rates=(0.0405, 0.0440))
    monitor = CurveMonitor(max_move_bps=25.0)
    alerts = monitor.compare_to_sod(sod, live)
    assert len(alerts) == 1
    assert alerts[0].code == "LARGE_CURVE_MOVE"
    assert "5.0Y" in alerts[0].message


def test_monitor_flags_tenor_mismatch() -> None:
    sod = YieldCurve(tenors=(2.0, 5.0), zero_rates=(0.04, 0.04))
    live = YieldCurve(tenors=(2.0, 10.0), zero_rates=(0.04, 0.04))
    monitor = CurveMonitor()
    alerts = monitor.compare_to_sod(sod, live)
    assert len(alerts) == 1
    assert alerts[0].code == "TENOR_MISMATCH"
    assert alerts[0].severity == "CRITICAL"
