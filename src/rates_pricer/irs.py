"""Vanilla Interest Rate Swap (IRS) valuation, par rate, DV01, and scenario testing."""

from __future__ import annotations

from dataclasses import dataclass

from rates_pricer.curve import YieldCurve


@dataclass(frozen=True)
class SwapValuation:
    """Container for IRS valuation metrics."""

    pv: float
    fixed_leg_pv: float
    float_leg_pv: float
    par_rate: float
    annuity: float
    dv01: float


@dataclass(frozen=True)
class InterestRateSwap:
    """Plain-vanilla single-curve fixed-vs-floating Interest Rate Swap.

    By convention, pay_fixed=True means paying fixed and receiving floating.
    """

    notional: float
    fixed_rate: float
    maturity_years: float
    fixed_freq: int = 2
    float_freq: int = 4
    pay_fixed: bool = True

    def __post_init__(self) -> None:
        if self.notional <= 0.0:
            raise ValueError("notional must be strictly positive.")
        if self.maturity_years <= 0.0:
            raise ValueError("maturity_years must be strictly positive.")
        if self.fixed_freq <= 0 or self.float_freq <= 0:
            raise ValueError("Payment frequencies must be positive integers.")

    def _schedule(self, freq: int) -> tuple[list[float], list[float]]:
        dt = 1.0 / freq
        n_full = int(round(self.maturity_years * freq))
        if abs(n_full * dt - self.maturity_years) < 1e-9:
            pay_dates = [(i + 1) * dt for i in range(n_full)]
        else:
            pay_dates = []
            t = dt
            while t < self.maturity_years - 1e-9:
                pay_dates.append(t)
                t += dt
            pay_dates.append(self.maturity_years)

        accrual_factors: list[float] = []
        prev = 0.0
        for d in pay_dates:
            accrual_factors.append(d - prev)
            prev = d
        return pay_dates, accrual_factors

    def annuity(self, curve: YieldCurve) -> float:
        """Return the PV01-scaled fixed-leg annuity per unit notional."""
        pay_dates, alphas = self._schedule(self.fixed_freq)
        return float(
            sum(
                alpha * curve.discount_factor(t)
                for t, alpha in zip(pay_dates, alphas, strict=True)
            )
        )

    def fixed_leg_pv(self, curve: YieldCurve) -> float:
        """Return present value of the fixed leg."""
        return self.notional * self.fixed_rate * self.annuity(curve)

    def float_leg_pv(self, curve: YieldCurve) -> float:
        """Return present value of the floating leg under single-curve discounting."""
        pay_dates, alphas = self._schedule(self.float_freq)
        prev = 0.0
        total = 0.0
        for t, alpha in zip(pay_dates, alphas, strict=True):
            fwd = curve.forward_rate(prev, t)
            total += alpha * fwd * curve.discount_factor(t)
            prev = t
        return self.notional * total

    def par_rate(self, curve: YieldCurve) -> float:
        """Return the fair fixed rate setting swap PV to zero."""
        ann = self.annuity(curve)
        if ann <= 0.0:
            raise ValueError("Annuity must be positive to compute par rate.")
        return float(self.float_leg_pv(curve) / (self.notional * ann))

    def pv(self, curve: YieldCurve) -> float:
        """Return net present value of the swap."""
        fixed_pv = self.fixed_leg_pv(curve)
        float_pv = self.float_leg_pv(curve)
        return (float_pv - fixed_pv) if self.pay_fixed else (fixed_pv - float_pv)

    def dv01(self, curve: YieldCurve, bump_bps: float = 1.0) -> float:
        """Return central-difference DV01 (PV change for a +1bp parallel rate move)."""
        if bump_bps <= 0.0:
            raise ValueError("bump_bps must be strictly positive.")
        up_pv = self.pv(curve.parallel_shift(+bump_bps))
        dn_pv = self.pv(curve.parallel_shift(-bump_bps))
        return float((up_pv - dn_pv) / (2.0 * bump_bps))

    def value(self, curve: YieldCurve) -> SwapValuation:
        """Compute a complete valuation snapshot for this swap."""
        fixed_pv = self.fixed_leg_pv(curve)
        float_pv = self.float_leg_pv(curve)
        net_pv = (float_pv - fixed_pv) if self.pay_fixed else (fixed_pv - float_pv)
        return SwapValuation(
            pv=net_pv,
            fixed_leg_pv=fixed_pv,
            float_leg_pv=float_pv,
            par_rate=self.par_rate(curve),
            annuity=self.annuity(curve),
            dv01=self.dv01(curve),
        )

    def parallel_scenario_table(
        self,
        curve: YieldCurve,
        shocks_bps: tuple[float, ...] = (-100.0, -50.0, -25.0, 0.0, 25.0, 50.0, 100.0),
    ) -> list[dict[str, float]]:
        """Evaluate swap PV and par rate across a grid of parallel rate shocks."""
        base_pv = self.pv(curve)
        rows: list[dict[str, float]] = []
        for shock in shocks_bps:
            shocked_curve = curve.parallel_shift(shock)
            shocked_pv = self.pv(shocked_curve)
            rows.append(
                {
                    "shock_bps": float(shock),
                    "pv": float(shocked_pv),
                    "pnl": float(shocked_pv - base_pv),
                    "par_rate": float(self.par_rate(shocked_curve)),
                }
            )
        return rows
