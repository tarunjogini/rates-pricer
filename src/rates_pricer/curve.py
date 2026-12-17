"""Yield curve representation with log-linear discount factor interpolation."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class YieldCurve:
    """Continuously compounded zero-rate curve indexed by year fractions.

    Discount factors are interpolated log-linearly between pillar tenors,
    which preserves strictly positive forward rates under monotone curves.
    """

    tenors: tuple[float, ...]
    zero_rates: tuple[float, ...]
    name: str = "USD_OIS"

    def __post_init__(self) -> None:
        if len(self.tenors) == 0:
            raise ValueError("YieldCurve requires at least one tenor pillar.")
        if len(self.tenors) != len(self.zero_rates):
            raise ValueError("tenors and zero_rates must have the same length.")
        if any(t <= 0.0 for t in self.tenors):
            raise ValueError("All tenors must be strictly positive year fractions.")
        if any(self.tenors[i] >= self.tenors[i + 1] for i in range(len(self.tenors) - 1)):
            raise ValueError("tenors must be strictly increasing.")
        if not all(np.isfinite(r) for r in self.zero_rates):
            raise ValueError("All zero_rates must be finite numbers.")

    @classmethod
    def flat(cls, rate: float, max_tenor: float = 30.0, name: str = "FLAT") -> YieldCurve:
        """Construct a flat continuously compounded yield curve."""
        if max_tenor <= 0.0:
            raise ValueError("max_tenor must be strictly positive.")
        return cls(tenors=(0.25, 1.0, max_tenor), zero_rates=(rate, rate, rate), name=name)

    def discount_factor(self, t: float) -> float:
        """Return discount factor P(0, t) using log-linear interpolation."""
        if t < 0.0:
            raise ValueError("Time t must be non-negative.")
        if t == 0.0:
            return 1.0

        pillar_t = np.array((0.0,) + self.tenors, dtype=float)
        pillar_log_df = np.array(
            (0.0,) + tuple(-r * ten for r, ten in zip(self.zero_rates, self.tenors, strict=True)),
            dtype=float,
        )

        if t <= self.tenors[-1]:
            log_df = float(np.interp(t, pillar_t, pillar_log_df))
        else:
            # Flat zero-rate extrapolation beyond the last pillar
            last_rate = self.zero_rates[-1]
            log_df = -last_rate * t

        return float(np.exp(log_df))

    def zero_rate(self, t: float) -> float:
        """Return the continuously compounded zero rate at time t."""
        if t <= 0.0:
            raise ValueError("Time t must be strictly positive.")
        return float(-np.log(self.discount_factor(t)) / t)

    def forward_rate(self, t1: float, t2: float) -> float:
        """Return the simple forward rate between t1 and t2."""
        if t1 < 0.0 or t2 <= t1:
            raise ValueError("Require 0 <= t1 < t2.")
        df1 = self.discount_factor(t1)
        df2 = self.discount_factor(t2)
        return float((df1 / df2 - 1.0) / (t2 - t1))

    def parallel_shift(self, bump_bps: float) -> YieldCurve:
        """Return a new YieldCurve shifted in parallel by bump_bps basis points."""
        shift = bump_bps / 10_000.0
        bumped = tuple(r + shift for r in self.zero_rates)
        return YieldCurve(
            tenors=self.tenors,
            zero_rates=bumped,
            name=f"{self.name}_{bump_bps:+.1f}bp",
        )
