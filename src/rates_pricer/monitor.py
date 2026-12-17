"""Lightweight market-data and curve validation monitor with structured alerts."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

import numpy as np

from rates_pricer.curve import YieldCurve


@dataclass(frozen=True)
class MarketQuote:
    """Single timestamped curve pillar quote."""

    tenor: float
    zero_rate: float
    timestamp: datetime


@dataclass(frozen=True)
class Alert:
    """Structured monitoring alert suitable for logs, dashboards, or webhook routing."""

    severity: str  # "WARNING" or "CRITICAL"
    code: str
    message: str


@dataclass(frozen=True)
class CurveMonitor:
    """Checks curve quotes for staleness, large SOD-vs-live moves, and invalid inputs."""

    max_staleness_seconds: float = 900.0
    max_move_bps: float = 25.0
    min_zero_rate: float = -0.05
    max_zero_rate: float = 0.25

    def check_quotes(
        self,
        quotes: list[MarketQuote],
        as_of: datetime | None = None,
    ) -> list[Alert]:
        """Validate raw pillar quotes for staleness and out-of-bounds values."""
        now = as_of or datetime.now(UTC)
        alerts: list[Alert] = []
        for q in quotes:
            if not np.isfinite(q.zero_rate):
                alerts.append(
                    Alert(
                        severity="CRITICAL",
                        code="NON_FINITE_QUOTE",
                        message=f"Tenor {q.tenor}Y has non-finite rate {q.zero_rate}.",
                    )
                )
                continue

            age_s = (now - q.timestamp).total_seconds()
            if age_s > self.max_staleness_seconds:
                alerts.append(
                    Alert(
                        severity="WARNING",
                        code="STALE_QUOTE",
                        message=(
                            f"Tenor {q.tenor}Y quote is {age_s:.0f}s old "
                            f"(limit {self.max_staleness_seconds:.0f}s)."
                        ),
                    )
                )

            if q.zero_rate < self.min_zero_rate or q.zero_rate > self.max_zero_rate:
                alerts.append(
                    Alert(
                        severity="CRITICAL",
                        code="OUT_OF_RANGE_QUOTE",
                        message=(
                            f"Tenor {q.tenor}Y rate {q.zero_rate:.4%} outside "
                            f"[{self.min_zero_rate:.2%}, {self.max_zero_rate:.2%}]."
                        ),
                    )
                )
        return alerts

    def compare_to_sod(self, sod_curve: YieldCurve, live_curve: YieldCurve) -> list[Alert]:
        """Compare a live curve against its start-of-day (SOD) mark for large moves."""
        if sod_curve.tenors != live_curve.tenors:
            return [
                Alert(
                    severity="CRITICAL",
                    code="TENOR_MISMATCH",
                    message="SOD and live curve tenors do not match.",
                )
            ]

        alerts: list[Alert] = []
        for t, r_sod, r_live in zip(
            sod_curve.tenors,
            sod_curve.zero_rates,
            live_curve.zero_rates,
            strict=True,
        ):
            move_bps = (r_live - r_sod) * 10_000.0
            if abs(move_bps) > self.max_move_bps:
                alerts.append(
                    Alert(
                        severity="WARNING",
                        code="LARGE_CURVE_MOVE",
                        message=(
                            f"Tenor {t}Y moved {move_bps:+.1f} bps vs SOD "
                            f"(threshold {self.max_move_bps:.1f} bps)."
                        ),
                    )
                )
        return alerts
