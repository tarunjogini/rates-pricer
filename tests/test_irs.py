from __future__ import annotations

import time

import pytest

from rates_pricer import InterestRateSwap, YieldCurve


def test_par_swap_has_zero_pv() -> None:
    curve = YieldCurve(
        tenors=(0.5, 1.0, 2.0, 5.0, 10.0),
        zero_rates=(0.041, 0.040, 0.039, 0.040, 0.042),
    )
    probe = InterestRateSwap(notional=10_000_000, fixed_rate=0.04, maturity_years=5.0)
    par = probe.par_rate(curve)
    par_swap = InterestRateSwap(notional=10_000_000, fixed_rate=par, maturity_years=5.0)
    assert par_swap.pv(curve) == pytest.approx(0.0, abs=1e-6)


def test_payer_and_receiver_swap_are_equal_and_opposite() -> None:
    curve = YieldCurve.flat(0.042)
    payer = InterestRateSwap(
        notional=5_000_000, fixed_rate=0.038, maturity_years=7.0, pay_fixed=True
    )
    receiver = InterestRateSwap(
        notional=5_000_000, fixed_rate=0.038, maturity_years=7.0, pay_fixed=False
    )
    assert payer.pv(curve) == pytest.approx(-receiver.pv(curve), abs=1e-9)
    assert payer.dv01(curve) == pytest.approx(-receiver.dv01(curve), abs=1e-9)


def test_payer_swap_has_positive_dv01() -> None:
    curve = YieldCurve.flat(0.04)
    swap = InterestRateSwap(
        notional=10_000_000, fixed_rate=0.04, maturity_years=5.0, pay_fixed=True
    )
    assert swap.dv01(curve) > 0.0


def test_scenario_table_zero_shock_matches_base_pv() -> None:
    curve = YieldCurve(tenors=(1.0, 3.0, 5.0), zero_rates=(0.038, 0.039, 0.041))
    swap = InterestRateSwap(notional=10_000_000, fixed_rate=0.04, maturity_years=5.0)
    rows = swap.parallel_scenario_table(curve, shocks_bps=(-50.0, 0.0, 50.0))
    base_row = next(r for r in rows if r["shock_bps"] == 0.0)
    assert base_row["pnl"] == pytest.approx(0.0, abs=1e-9)
    assert base_row["pv"] == pytest.approx(swap.pv(curve), abs=1e-9)


def test_pricing_performance_benchmark() -> None:
    curve = YieldCurve(
        tenors=(0.5, 1.0, 2.0, 5.0, 10.0),
        zero_rates=(0.04, 0.041, 0.042, 0.043, 0.044),
    )
    swap = InterestRateSwap(notional=10_000_000, fixed_rate=0.042, maturity_years=10.0)
    start = time.perf_counter()
    for _ in range(500):
        swap.value(curve)
    elapsed = time.perf_counter() - start
    assert elapsed < 2.0
