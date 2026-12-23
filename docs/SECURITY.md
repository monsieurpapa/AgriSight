# AgriSight: security

Last reviewed 23 December 2026 against `main` at `3e01961`.

This page explains how to report a problem, how AgriSight is protected and what must be true before real partner data goes in.

This repository is public. **Open vulnerabilities are not listed here**; they are tracked privately until fixed. Section 4 describes the rules the code must follow, not a claim that every endpoint already meets them.

## 1. Reporting a vulnerability

- **Do not open a public issue or pull request** that describes the problem.
- Write to `support@agrisight.org` with "Security" in the subject. Include what you found, how to reproduce it and what it could affect.
- Do not test on the live demo in a way that reads, changes or deletes other people's data, or slows the service down. A local copy is best.

> **To confirm before relying on this:** that the mailbox above is monitored. GitHub's private vulnerability reporting is currently off for this repository; turning it on (Settings → Security) gives reporters a private channel.

Only the current `main` branch, which is what the live demo runs, receives security fixes.

## 2. What we protect

| Asset | Why it matters |
|---|---|
| Accounts: name, email, organisation, role, phone | Can reveal who works for which humanitarian organisation in a conflict zone |
| Report requests and recipients | Show which territories an organisation is watching |
| Territory-level conflict and displacement data | Public sources, but combined views could be misused to target people |
| Integrity of scores and reports | A false figure can misdirect food aid |
| Keys for Sentinel Hub, ACLED, HDX, email and hosting | Cost, licence breach and access to infrastructure |

**Who we plan for:** automated scanners and password guessing, a stolen or shared account, a partner seeing another partner's data, someone feeding in false data, leaked keys, and compromised dependencies.

**Data we refuse to hold:** information on individual farmers or households, beneficiary lists, staff movements, and precise locations of people or aid workers.

## 3. How it is built

| Area | Current design |
|---|---|
| Hosting | Railway, `europe-west4`. Services: `web`, `worker`, PostGIS, Redis |
| Origin | The app and API share one origin |
| Transport | HTTPS redirect and HSTS outside debug mode |
| Sign-in | **Django sessions.** Login issues no JWT or API token |
| Cookies | `Secure` and `SameSite=Lax` outside debug mode; the session cookie is `HttpOnly` |
| CSRF | Token required on session-authenticated writes |
| Passwords | Stored as salted one-way hashes by Django |
| API default | Sign-in required unless a view explicitly allows public access |
| Request limits | A general per-address API limit, plus stricter limits on selected account endpoints |
| Browser headers | Content-Security-Policy, no framing, `nosniff`, referrer and permissions policies |
| Live updates | WebSocket connections require a signed-in session |
| Errors | Outside debug mode, unhandled API errors return a generic message |
| History | Changes to users, organisations, subscription plans and regions are versioned and soft-deleted |
| Start-up guard | The app refuses to start outside debug mode with the default `SECRET_KEY` |
| API keys | Stored as SHA-256 hashes and shown once. **No endpoint accepts them for sign-in yet** |

Older documents, including `ARCHITECTURE.md` and the README, still describe "JWT-in-Cookies". That is out of date; this page is correct.

## 4. Access rules

### Roles

| Role | Intended permissions |
|---|---|
| Administrator | Everything |
| Humanitarian | View data and analytics, export data, generate reports |
| Cooperative | View data, analytics and stress events; manage regions |
| Government | View data and analytics; manage organisations; view all regions |
| Researcher | View data, analytics, stress events and conflict events; export data |

### Rules every change must meet

1. **The server decides.** Hiding a menu item is not access control. Every endpoint checks the role itself.
2. **Organisation boundary.** Except for administrators and roles with an explicit "view all" permission, users see only their own organisation's records and the regions it was granted. This covers reads, writes, background tasks, exports and WebSocket messages.
3. **Users cannot raise their own access.** Role and organisation are set only by an administrator.
4. **Least privilege.** New accounts start with the lowest useful access.
5. **Tests prove it.** Each endpoint has a test for signed out, wrong role and wrong organisation.
6. **Public endpoints are deliberate.** Each one is listed in review with the reason, and has a request limit.

## 5. Secrets

- Secrets live only in the hosting provider's variables or a local `.env`, which Git ignores. Never in code, docs, issues, logs or chat.
- `VITE_` variables are built into the public frontend. Never put a secret in one.
- Use separate values for local, demo and production.
- Rotate a secret immediately if it may have leaked, and whenever someone with access leaves. Deleting it from Git is not enough.

| Secret | Used by |
|---|---|
| `SECRET_KEY` | `web`, `worker` |
| `DATABASE_URL`, `REDIS_URL` | `web`, `worker` |
| `DEMO_PASSWORD` | `web`, demo only |
| `SENTINEL_HUB_CLIENT_ID`, `SENTINEL_HUB_CLIENT_SECRET` | `web`, `worker` |
| `ACLED_API_KEY`, `HDX_API_TOKEN` | `web`, `worker` |
| `EMAIL_HOST_PASSWORD` | `web`, `worker` |

`ADMIN_EMAILS` is not secret, but it grants full administrator rights at the next start. Treat a change to it like a change to a secret.

## 6. Personal data

- Collect only what the service needs. The [privacy page](../agrisight/frontend/src/pages/Privacy.jsx) lists it for users and must match what the code does.
- Never use real partner or personal data in demos, tests or screenshots.
- Logs hold IP addresses and browser types. Do not log passwords, tokens or report contents.
- Deletion requests are promised within 30 days. Records are soft-deleted by default, so a request also needs a permanent deletion step.
- A report's feedback link works without sign-in. Treat it as private to the recipient.

## 7. Secure development

- Changes reach `main` through a pull request with both CI jobs passing. `main` deploys automatically.
- Review checks access rules, input validation, secrets and new public endpoints.
- Validate input on the server. Use the ORM rather than hand-built SQL.
- Load machine-learning model files only if we produced them. Python model files can run code when opened.
- Keep simulated and real data distinguishable at every step.

**Current gaps**

| Gap | Action |
|---|---|
| Django 4.2 is past its support window (ended April 2026) | Move to Django 5.2 LTS (supported until April 2028) |
| No automated dependency or secret scanning | Enable Dependabot and GitHub secret scanning |
| `main` has no branch protection | Require a pull request and passing checks |
| The script policy still allows inline and `eval` scripts | Remove `unsafe-inline` and `unsafe-eval` |

## 8. Backups and incidents

**Backups: there are none today.** No partner data goes in until daily backups run, are stored apart from the database and have been restored once as a test.

**If something goes wrong**

1. **Contain:** disable the account, rotate the key or take the service offline.
2. **Preserve:** save logs and note the times before changing anything else.
3. **Assess:** whose data, which organisations, and whether anyone could be at physical risk.
4. **Tell people:** affected users and partners without undue delay, starting with anyone whose safety may be affected.
5. **Fix and learn:** patch, add a test, and write down what changed.

> **To confirm:** the named person who leads an incident, and any legal notice periods that apply to the operating entity and its partners.

## 9. Gate for real partner data

- [ ] Private access-control findings fixed, with tests
- [ ] Backups running and one restore tested
- [ ] Supported Django version
- [ ] Email verification mandatory, with a working mail server
- [ ] Demo mode and demo seeding off; demo accounts removed
- [ ] Dependency and secret scanning on; `main` protected
- [ ] Monitored security mailbox and named incident lead
- [ ] Privacy, Terms and data-source licences reviewed
- [ ] Partner agreement covers what data is shared and who may see it
