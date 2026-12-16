# Tests

All automated tests, what they cover, and how to run them. CI runs every one of them on each push to `main` ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)).

## How to run

```bash
cd backend  && uv run pytest        # Python tests
cd frontend && npm test             # Vitest tests
```

## Backend (`backend/tests/`)

| # | File | Test | Covers |
|---|---|---|---|
| 1 | `test_health.py` | `test_health_returns_ok_and_version` | `/api/health` returns status and version |
| 2 | `test_health.py` | `test_unknown_api_route_is_404` | Unknown API routes return 404 |

## Frontend (`frontend/src/`)

| # | File | Test | Covers |
|---|---|---|---|
| 3 | `lib/format.test.ts` | uses whole dollars for large amounts | Currency formatting ≥ $100 |
| 4 | `lib/format.test.ts` | keeps cents for small amounts | Currency formatting < $100 |
| 5 | `lib/format.test.ts` | renders a dash for non-finite input | NaN/Infinity guard |
| 6 | `lib/format.test.ts` | compacts large counts | 40000 → "40K" |
| 7 | `lib/format.test.ts` | rounds shares to whole percents | 0.354 → "35%" |

## Still to come

Required by the brief and not yet written: at least 5 cost-engine tests (including one proving levers are not double-counted) and at least 2 tests on validating LLM output.
