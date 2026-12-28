# Exact-Time Zero-Cost Cron Setup (`cron-job.org`)

GitHub Actions scheduled workflows on free public repositories regularly experience **6–7 hour jitter** and hit Render Free Tier during peak cron bursts (causing intermittent `HTTP 502` on cold wake-ups).

For exact IST scheduling at **$0/month**, configure these jobs on [cron-job.org](https://cron-job.org/) (free tier supports custom `POST` headers and 30s–60s timeouts):

| Job | Time (IST) | Method | URL |
| --- | --- | --- | --- |
| Morning Sadhana Digest | `06:00` daily | `POST` | `https://<YOUR-API>/api/admin/jobs/run/sadhana_digest?window=morning` |
| Overdue Goal Sweep | `08:30` daily | `POST` | `https://<YOUR-API>/api/admin/jobs/run/overdue_sweep` |
| Token & Export Cleanup | `09:00` daily | `POST` | `https://<YOUR-API>/api/admin/jobs/run/purge_expired_tokens` |
| Evening Sadhana Digest | `19:00` daily | `POST` | `https://<YOUR-API>/api/admin/jobs/run/sadhana_digest?window=evening` |

### Required Header (all jobs)
- `X-Cron-Secret`: exact value of `CRON_JOB_SECRET` from Render → Environment
- `Content-Type`: `application/json`

> **Tip:** Schedule a lightweight `GET https://<YOUR-API>/api/health` job 2 minutes before each `POST` so Render Free Tier + Neon Serverless Postgres are already warm when the job fires.
