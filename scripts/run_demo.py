"""End-to-end demo: price a 5Y IRS, print scenario PnL, and run SOD-vs-live monitoring."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from rates_pricer import CurveMonitor, InterestRateSwap, MarketQuote, YieldCurve


def main() -> None:
    sod_curve = YieldCurve(
        tenors=(0.5, 1.0, 2.0, 3.0, 5.0, 7.0, 10.0),
        zero_rates=(0.0430, 0.0425, 0.0405, 0.0398, 0.0395, 0.0400, 0.0410),
        name="USD_OIS_SOD",
    )
    live_curve = YieldCurve(
        tenors=(0.5, 1.0, 2.0, 3.0, 5.0, 7.0, 10.0),
        zero_rates=(0.0432, 0.0428, 0.0410, 0.0405, 0.0430, 0.0412, 0.0418),
        name="USD_OIS_LIVE",
    )

    swap = InterestRateSwap(
        notional=10_000_000,
        fixed_rate=0.0400,
        maturity_years=5.0,
        pay_fixed=True,
    )
    val = swap.value(live_curve)

    print("=== 5Y Payer IRS Valuation (Notional: $10,000,000, Fixed: 4.00%) ===")
    print(f"Net PV      : ${val.pv:,.2f}")
    print(f"Fixed Leg PV: ${val.fixed_leg_pv:,.2f}")
    print(f"Float Leg PV: ${val.float_leg_pv:,.2f}")
    print(f"Par Rate    : {val.par_rate:.4%}")
    print(f"DV01        : ${val.dv01:,.2f} / bp")

    print("\n=== Parallel Shock Scenarios ===")
    print(f"{'Shock (bps)':>11} | {'PV ($)':>14} | {'PnL ($)':>14} | {'Par Rate':>9}")
    print("-" * 58)
    for row in swap.parallel_scenario_table(live_curve):
        print(
            f"{row['shock_bps']:>+11.0f} | {row['pv']:>14,.2f} | "
            f"{row['pnl']:>14,.2f} | {row['par_rate']:>9.4%}"
        )

    print("\n=== Market Data & SOD Reconciliation Monitor ===")
    now = datetime.now(UTC)
    quotes = [
        MarketQuote(tenor=2.0, zero_rate=0.0410, timestamp=now - timedelta(minutes=2)),
        MarketQuote(tenor=5.0, zero_rate=0.0430, timestamp=now - timedelta(minutes=25)),
    ]
    monitor = CurveMonitor(max_staleness_seconds=900.0, max_move_bps=25.0)
    alerts = monitor.check_quotes(quotes, as_of=now) + monitor.compare_to_sod(
        sod_curve, live_curve
    )
    if not alerts:
        print("OK — No alerts triggered.")
    else:
        for alert in alerts:
            print(f"[{alert.severity}] {alert.code}: {alert.message}")


if __name__ == "__main__":
    main()
