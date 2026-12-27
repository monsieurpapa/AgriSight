# API Guide

AgriSight provides a RESTful API for programmatic access to satellite intelligence and agricultural metrics.

## 🔐 Authentication

The API uses **login sessions**. Sign in, keep the cookies, and send the CSRF token with every write.

```bash
BASE=http://localhost:8000
curl -c jar "$BASE/api/auth/csrf/"
curl -b jar -c jar -H 'Content-Type: application/json' \
     -d '{"email": "you@example.org", "password": "..."}' "$BASE/api/auth/login/"
curl -b jar "$BASE/api/v1/geospatial/regions/"
# Writes: add -H "X-CSRFToken: <the csrftoken cookie>"
```

Scripts can use HTTP Basic authentication over HTTPS instead. Bearer tokens are not accepted, and keys created on the API Keys page do not sign requests in yet.

---

## 📍 Core Endpoints

| Endpoint | Method | Description |
| :--- | :--- | :--- |
| `/api/v1/geospatial/regions/` | GET | List all monitored regions. |
| `/api/v1/satellite-processing/process/` | POST | Trigger satellite data ingestion for a region. |
| `/api/v1/analytics/stress-events/` | GET | Get vegetation stress events. |
| `/api/v1/reports-alerts/alerts/` | GET | List system alerts. |

## 📊 Response Format

Lists are paginated, 20 per page (`?page=2`):

```json
{ "count": 23, "next": "http://.../?page=2", "previous": null, "results": [ ... ] }
```

Regions are GeoJSON: `results` is a `FeatureCollection`, and each feature keeps its fields under `properties`.

---

## 🛠️ Errors & Rate Limiting

### Errors

| Status | Meaning | Body |
| :--- | :--- | :--- |
| 400 | A parameter or field is wrong | The field name and its messages, e.g. `{"days": ["A whole number is required."]}` |
| 401 / 403 | Not signed in, or not allowed | `{"detail": "..."}` or `{"error": "..."}` |
| 404 | Not found, or not visible to you | `{"detail": "..."}` |
| 429 | Rate limit reached | See the `Retry-After` header |

### Rate limiting
- **Default**: 1,000 `/api/` requests per hour per IP. Change it with `API_RATE_LIMIT_REQUESTS` and `API_RATE_LIMIT_WINDOW_SECONDS`.
- **Failed sign-ins**: 10 per account per hour, over the login form and HTTP Basic together. Then the account refuses new sign-ins until an hour after the first failure; the login endpoint answers 429, Basic answers as for a wrong password. Signing in or resetting the password clears the count. Change it with `LOGIN_FAILURE_LIMIT` and `LOGIN_FAILURE_WINDOW_SECONDS`.
- Password resets are limited to 3 per hour per IP.

## 📖 Interactive Documentation

With the stack running:
- **Swagger UI**: `http://localhost:8000/api/docs/`
- **ReDoc**: `http://localhost:8000/api/redoc/`
- **OpenAPI schema**: `http://localhost:8000/api/schema/`
