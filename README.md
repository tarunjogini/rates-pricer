# rates-pricer

[![CI](https://github.com/tarunjogini/rates-pricer/actions/workflows/ci.yml/badge.svg)](https://github.com/tarunjogini/rates-pricer/actions/workflows/ci.yml)

A clean, typed Python library demonstrating production-style **Rates derivatives valuation**, **automated testing**, and **SOD-vs-live curve monitoring**.

## Features
- **Yield Curve (`rates_pricer.curve`):** Log-linear discount factor interpolation, zero/forward rate extraction, parallel curve shifts, and strict input validation.
- **Interest Rate Swap (`rates_pricer.irs`):** Single-curve fixed/float leg valuation, par swap rate, central-difference DV01, and parallel shock scenario tables.
- **Curve Monitor (`rates_pricer.monitor`):** Automated checks for stale quotes, non-finite/out-of-range inputs, tenor mismatches, and large SOD-vs-live moves, emitting structured alerts.
- **CI Quality Gates:** GitHub Actions workflow running `ruff`, `mypy --strict`, and `pytest`.

## Quickstart

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Run end-to-end pricing, scenario, and monitoring demo
python scripts/run_demo.py

# Run checks
ruff check src tests scripts
mypy src
pytest -v
```

## Disclaimer
Built solely for demonstration and learning purposes using synthetic market data. Contains no proprietary code, models, or data from any employer.
