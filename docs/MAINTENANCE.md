# Maintenance routine

Seven jobs keep the code healthy. They run together once a week and end in **one pull request**. The limits CI enforces (lint, no network in tests, bundle budget) hold the line in between.

## The jobs

| # | Job | How | Done when |
| :--- | :--- | :--- | :--- |
| 1 | Delete dead code | `npx knip` in `frontend/`; `ruff check --select F401,F841` and `vulture apps --min-confidence 80` in `backend/` | Nothing unused remains, or the reason it stays is in the pull request |
| 2 | Fuzz for crashes | `python ../scripts/fuzz_api.py` in `backend/`, new seed each week | Every crash has a fix and a test in `apps/core/test_fuzz_regressions.py` |
| 3 | Inline shipped experiments | Search for flags, `_v2` copies, prototypes, and workarounds marked temporary | A flag with one live value is gone, along with its losing branch |
| 4 | Fix flaky tests | Suite 3 times with `--shuffle --parallel`; Vitest 3 times; CI re-runs since last week | The cause is fixed. Never add a retry, a sleep or a skip |
| 5 | Speed up CI | Step timings of the last runs on `main` | The slowest step is faster, or cannot be without dropping a check |
| 6 | Shrink the bundle | `pnpm build && node scripts/check-bundle.mjs` | Under budget; the budget is lowered after a real gain |
| 7 | Update the docs | Compare docs with the week's merged changes; check links and commands | Every command and URL in a changed area was tried |

## Rules

- **Evidence before deletion.** Check for dynamic use: Celery task names, Django admin, `apps.py` signals, Dockerfiles, Makefile, scripts.
- **Never delete** migrations, legal pages, research notebooks, `DESIGN.md` tokens or IPC phase colours in this routine.
- **`DEMO_MODE` and `DEMO_SEED` are settings, not experiments.** They stay until the pilot has real data.
- **A job with nothing to do changes nothing.** No pull request at all is a good week.
- **Behaviour changes** beyond a crash fix, new dependencies, and anything touching permissions are listed first in the pull request.
- **Merging to `main` deploys the demo.** The weekly run opens the pull request; a person merges it.
- **Unfixed security problems are never written in this repository**, its pull requests or its issues: it is public. Report them privately to the owner (see `SECURITY.md`).
- Both CI jobs must pass, and the built site must be opened in a browser: a passing build does not prove that pages render.

## Baseline, 23 December 2026

| Measure | Before | After |
| :--- | :--- | :--- |
| First-load JavaScript (gzip) | 375 kB | 136 kB |
| Files cached for offline use | 2,761 kB | 1,364 kB |
| Frontend packages (direct, runtime) | 56 | 26 |
| ESLint errors | 41 | 0 |
| Backend tests | 187 | 205 |
| Crashes found by the fuzzer | about 10 bugs | 0 |

## Left for a decision

- `celery_worker/tasks.py` and `tasks_sentinel_hub.py` are copied into the local Docker image, but nothing loads them.
- `AgriSight Frontend Implementation Guide (1).md` nearly duplicates the file without `(1)`.
- `backend/agrisight/utils.js` is an Earth Engine research script by another author. The app does not use it, but it is copied into the Docker image; `googleearthengine/` would suit it better.
- 24 methods in `frontend/src/lib/api.js` have no screen yet. They are not in the way, but nothing tests them.
- `prototype/` contains a Windows virtual environment, and `sentinelhub/` 58 MB of notebook caches.

## Tried without success

- **CI, 28 December 2026:** installing system packages without `apt-get update`. The package lists in the runner image are weeks old, so downloads fail and the refresh runs anyway.
