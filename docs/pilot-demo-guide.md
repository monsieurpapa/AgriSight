# AgriSight pilot demo guide

**Live demo:** https://agrisight.up.railway.app (Railway, `europe-west4`; auto-deploys from `main`)

## Demo accounts

| Account | Email | Role |
|---|---|---|
| Admin | `admin@agrisight.example` | Full access: users, organizations, API keys, reports |
| Field officer | `field@agrisight.example` | Day-to-day monitoring view |

Both accounts share one password, kept in the web service's `DEMO_PASSWORD` variable on Railway. It is not stored in this repository. To rotate it, change the variable; the next start of `seed_demo` resets both accounts.

**Your own administrator account:** list the address in the web service's `ADMIN_EMAILS` variable (comma-separated). On each start, any existing account with that address becomes an administrator. Its password is never changed, and no account is created: sign up first, then redeploy.

## What is real and what is simulated

The amber banner across the top of every page tells visitors that the site is a demo.

| Data | Status |
|---|---|
| Territory boundaries for 23 territories in Ituri, North Kivu and South Kivu (Irumu, Djugu, Masisi, Rutshuru, Uvira, Fizi…) | **Real.** OCHA COD-AB from HDX, downloaded on first start and simplified to about 200 m |
| Areas in hectares | **Real.** Computed with an equal-area projection (EPSG:6933) |
| NDVI time series (18 scenes per territory) | **Simulated.** Masisi, Rutshuru, Djugu and other conflict-affected territories are given a realistic dip |
| Crop stress events, conflict events, alerts | **Simulated.** Every record is tagged `[Simulated]` |
| Conflict-impact PDF reports | Generated for real by the Celery worker. Each report carries a "SIMULATED inputs" warning while the inputs come from demo data |

## 5-minute demo script

1. **Sign in** as the field officer. The **Dashboard** shows NDVI health and active alerts across the 23 territories.
2. **Map:** the real territory outlines, coloured by vegetation health. Click Masisi or Djugu.
3. **Alerts:** the alert counts in the sidebar come from the database and are not hard-coded.
4. **Analytics:** NDVI trends, recent stress events and recent conflict events.
5. **Reports:** sign in as the admin, generate a conflict-impact report for a territory, and download the PDF once the worker finishes (about 10–30 s). Point out the data-provenance warnings.
6. **Admin:** users, organizations and API keys. This shows the multi-tenant setup an NGO consortium would use.

## Turning on real data

Set these variables on **both** the `web` and `worker` services in Railway, then redeploy.

| Feed | Variables | Effect |
|---|---|---|
| Sentinel-2 imagery (NDVI) | `SENTINEL_HUB_CLIENT_ID`, `SENTINEL_HUB_CLIENT_SECRET` | Real vegetation indices replace the simulated scenes |
| ACLED conflict events | `ACLED_API_KEY`, `ACLED_EMAIL` | Real conflict events in reports and analytics |
| HDX / humanitarian data | `HDX_API_TOKEN` | Higher rate limits for the HDX downloads |
| Email (verification, password reset) | `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, then `ACCOUNT_EMAIL_VERIFICATION=mandatory` | Sign-ups must verify their email address. The demo uses `optional` because it has no mail server |
| Social sign-in | `GOOGLE_OAUTH_CLIENT_ID` (likewise `FACEBOOK_`, `GITHUB_`) plus the matching provider app in Django admin | The buttons appear only once a provider is configured |

For a real pilot, set `DEMO_MODE=False` and `DEMO_SEED=false` to remove the banner and stop seeding demo data.

## Infrastructure

- **Services:** `web` (Django and the built React app on one origin, uvicorn), `worker` (Celery), `PostGIS`, `Redis`.
- **Start-up:** `web` runs migrations, then `seed_demo` (idempotent; it loads the OCHA boundaries if they are missing), then uvicorn on `$PORT`. The health check is `/health/`.
- **Hostname:** `ALLOWED_HOSTS`, `FRONTEND_URL`, `CSRF_TRUSTED_ORIGINS` and `CORS_ALLOWED_ORIGINS` are pinned to `agrisight.up.railway.app`. If the domain changes, update all four (and `FRONTEND_URL` on `worker`).
- **CI:** GitHub Actions runs the backend suite on PostGIS and Redis, checks for missing migrations, and runs vitest and the production build on every PR.

## Known gaps before a production pilot

- **Backups:** PostGIS has none. Railway keeps backups only on its Pro plan; the alternative is nightly database dumps to separate storage. Decide before real partner data goes in.
- **Real data:** Sentinel Hub and ACLED keys are not set yet. Once they are, the worker's built-in scheduler fetches Sentinel-2 imagery for every territory each Sunday at 01:00 and refreshes NDVI baselines at 02:00. Keep the worker at one replica: two would run the schedule twice.
- **Email:** no mail server, so sign-ups are not verified yet.
- **Privacy and Terms:** drafts are live (PR #12). Still to confirm: legal entity name, a monitored contact mailbox, the 30-day response and deletion commitments, governing law, and ACLED's licence. Have them reviewed before partner data goes in.
- **Charts:** some chart series still use the chart library's default colours.
- The full blocker audit (17 Dec) is in `docs/audit/blocker-map.html`.
