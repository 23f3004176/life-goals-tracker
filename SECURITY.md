# Security Policy

## Supported Versions

| Version | Supported |
| ------- | --------- |
| `2.x` (Vue 3 + Flask + Redis + Celery) | :white_check_mark: |
| `1.x` (Legacy React/Firebase) | :x: |

## Reporting a Vulnerability

Please **do not** report security vulnerabilities through public GitHub issues.

Instead, report them privately using **GitHub Security Advisories**:
1. Open the repository **Security** tab.
2. Click **Report a vulnerability**.
3. Provide a clear description, steps to reproduce, and potential impact.

We aim to acknowledge reports within **48 hours** and provide a fix or mitigation plan promptly.

## Production Security Checklist

Before deploying Sankalp publicly:
- Replace `SECRET_KEY` and `JWT_SECRET_KEY` in `.env` with strong random values (never commit `.env`); production mode refuses to boot with weak or default placeholders.
- `ENABLE_DEMO_LOGIN` defaults to `false` in `ProductionConfig`; only enable it deliberately for public showcase deployments.
- Server-side JWT logout revocation (`POST /api/auth/logout` backed by `revoked_tokens` + Redis/cache blocklist) is enabled out of the box.
- Restrict `CORS_ORIGINS` strictly to your production domain(s).
- Use PostgreSQL + TLS-protected Redis and run Flask behind Gunicorn + Nginx/HTTPS.
- Rotate seeded admin credentials (`admin@sankalp.in`) immediately after first login.
