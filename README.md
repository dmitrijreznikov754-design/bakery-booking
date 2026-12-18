# Bakery Booking — refactoring of a legacy service

Booking of tables and pre-orders for a bakery/cafe: tariffs, discounts, seat limits, JSON storage,
minimal web form. `booking_legacy.py` (v1) is the intentionally messy "before";
`booking_v2/` is the refactored "after". Both pass the **same** test-suite.

## Quick start

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt && playwright install chromium
sh scripts/install-hooks.sh              # pre-commit quality gate
pytest -m "not e2e"                      # unit tests (v1 + v2)
pytest -m e2e                            # Playwright E2E (starts the servers itself)
python -m booking_v2.web_app --port 8000 # open http://127.0.0.1:8000
```

## Architecture (v2)

| Module | Responsibility |
|---|---|
| `models.py` | `dataclass` models, `StrEnum`, constants, domain exceptions, validation |
| `strategies.py` | Strategy pattern: `TariffStrategy` per booking kind, `DiscountStrategy` rules |
| `storage.py` | JSON storage; `transaction()` context manager (save only if no error) |
| `service.py` | `BookingService`: use cases, seat limits; no `input()` / `print()` |
| `web_app.py` | Entry point + HTML form (stdlib `http.server`) |

New tariff = one line in `TARIFFS`; new discount = one class in `DISCOUNTS`. No `if/elif` chains.

## Before / After

| Metric | Было (v1) | Стало (v2) |
|---|---|---|
| Ruff warnings (E,F,I,UP,B,SIM,C90) | 8 | 0 |
| Max cyclomatic complexity (radon) | 22 | 7 |
| Modules | 1 | 5 (+ `__init__.py`) |
| Tests | 0 | 21 unit functions (69 runs on v1+v2) + 2 E2E (4 runs) |
| Type hints | none | 100% |
| `input()`/`print()` in business logic | yes | no |

Reproduce: `sh scripts/metrics.sh booking_legacy.py` and `sh scripts/metrics.sh booking_v2`.

## Quality gate

`.git/hooks/pre-commit` runs `ruff check .`, `ruff format --check .`, `pytest -m "not e2e"`
and blocks the commit if any of them fails. Install: `sh scripts/install-hooks.sh`.
`booking_legacy.py` is excluded from `ruff check .` on purpose (it is the "before" snapshot).

## CI

`.github/workflows/ci.yml` runs on every push to `main` and every pull request:
`ruff check .` → `ruff format --check .` → unit tests → Playwright E2E.
