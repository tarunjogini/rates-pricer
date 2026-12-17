from __future__ import annotations

import math

import pytest

from rates_pricer import YieldCurve


def test_discount_factor_at_zero_is_one() -> None:
    curve = YieldCurve.flat(0.04)
    assert curve.discount_factor(0.0) == 1.0


def test_flat_curve_exact_discount_factor_and_zero_rate() -> None:
    r = 0.045
    curve = YieldCurve.flat(r)
    for t in (0.25, 0.5, 1.0, 2.5, 5.0, 10.0):
        assert curve.discount_factor(t) == pytest.approx(math.exp(-r * t), rel=1e-12)
        assert curve.zero_rate(t) == pytest.approx(r, rel=1e-12)


def test_forward_rate_consistency_with_discount_factors() -> None:
    curve = YieldCurve(tenors=(1.0, 2.0, 5.0), zero_rates=(0.03, 0.035, 0.04))
    fwd = curve.forward_rate(1.0, 2.0)
    df1 = curve.discount_factor(1.0)
    df2 = curve.discount_factor(2.0)
    assert df1 / df2 == pytest.approx(1.0 + fwd * (2.0 - 1.0), rel=1e-12)


def test_parallel_shift_moves_zero_rates_exactly() -> None:
    curve = YieldCurve(tenors=(1.0, 5.0, 10.0), zero_rates=(0.03, 0.035, 0.04))
    shifted = curve.parallel_shift(25.0)
    assert shifted.zero_rates == pytest.approx((0.0325, 0.0375, 0.0425), rel=1e-12)


@pytest.mark.parametrize(
    ("tenors", "rates"),
    [
        ((), ()),
        ((1.0, 2.0), (0.03,)),
        ((0.0, 1.0), (0.03, 0.04)),
        ((2.0, 1.0), (0.03, 0.04)),
        ((1.0, 2.0), (0.03, float("nan"))),
    ],
)
def test_invalid_curve_inputs_raise(tenors: tuple[float, ...], rates: tuple[float, ...]) -> None:
    with pytest.raises(ValueError):
        YieldCurve(tenors=tenors, zero_rates=rates)
