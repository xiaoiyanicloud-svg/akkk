# AKKK V5.2 Production Deployment Guide

1. Build static frontends:
   - `cd frontend && npm ci && npm run build` -> copy `dist/` to `/var/www/akkk-frontend/dist`
   - `cd admin && npm ci && npm run build` -> copy `dist/` to `/var/www/akkk-admin/dist`
2. Configure environment variables (`PG_PASSWORD`, `APP_SECRET`, `DASHSCOPE_API_KEY` or `GEMINI_API_KEY`).
3. Start PostgreSQL 16 + FastAPI API:
   - `cd deploy && docker compose up -d --build`
4. Configure Nginx (`deploy/nginx.conf`) with HTTPS/TLS for `qr.example.com` (302 entry isolation), `app.example.com`, and `admin.example.com`.
5. Schedule nightly database backup (`deploy/backup_pg.sh`) and 72h privacy photo purge (`docker compose exec api python tools/purge_expired_photos.py`).
