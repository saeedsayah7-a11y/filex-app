# FILEX CRM — deployable foundation

A Persian RTL, mobile-first Flask CRM with office-scoped data, login, owner/admin/agent roles, properties, customers, follow-ups, deals and commission split, plus PWA install manifest/service worker.

## Run locally
1. Python 3.11+
2. `python -m venv .venv && source .venv/bin/activate` (Windows: `.venv\\Scripts\\activate`)
3. `pip install -r requirements.txt`
4. `python app.py`
5. Open `/setup` once, create the office owner, then sign in.

## Production deployment
- Set `SECRET_KEY` to a long random secret.
- Set `DATABASE_URL` to a managed PostgreSQL connection string.
- Deploy with the included `Procfile` on a Python hosting provider.
- Use HTTPS; then open the site in Chrome/Android and choose “Install app” / “Add to Home screen”.
- Configure automated database backups at the hosting/database provider.

## Important production hardening before handling real client data
This is a working foundation, not yet security-audited or ready for public multi-tenant SaaS sales. Before live use: add CSRF protection, rate limiting, password reset/MFA, audit logs, user deactivation/edit flows, secure session cookie settings, database migrations, automated tests, file/photo uploads with access controls, export/restore workflows, and tenant-isolation tests. Offline mode currently caches the app shell only; it does not queue writes or synchronize offline edits.
