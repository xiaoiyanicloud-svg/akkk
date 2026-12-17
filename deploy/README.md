# AKKK 生产部署指南（阿里云 ECS + Cloudflare + PostgreSQL 16）

本指南对应 **5 张核心表架构**（`merchants`、`merchant_users`、`product_models`、`telemetry_events`、`claim_tickets`）与 **302 印刷短码域物理隔离**规范。

---

## 一、域名规划与物理隔离
- **`qr.example.com`**：纯印刷短码入口域（仅配置 Nginx `location /g/` 反代至后端返回 `302` 跳转，永远不承载正文，避免换域或备案变更导致已贴出厂的贴纸作废）。
- **`app.example.com`**：C 端买家扫码 H5 业务域。
- **`admin.example.com`**：B 端商家工作台（含 `/cdn/`、`/uploads/` 媒体反代及 `/sys-admin/` 运维台）。

> 建议在 Cloudflare 启用 **Full (Strict)** SSL 并挂载 Cloudflare Origin Certificate 至服务器 `/etc/nginx/ssl/`。

---

## 二、构建双端静态产物（务必注入生产域名变量）

```bash
# 1. C 端 H5（注入 DemoHub 跳转工作台地址）
cd frontend
npm ci
VITE_ADMIN_BASE_URL=https://admin.example.com npm run build
# 将 frontend/dist/ 部署至 /var/www/akkk-frontend/dist

# 2. B 端商家工作台（注入「预览用户扫码端」地址）
cd ../admin
npm ci
VITE_H5_BASE_URL=https://app.example.com npm run build
# 将 admin/dist/ 部署至 /var/www/akkk-admin/dist
```

---

## 三、启动 PostgreSQL 16 + FastAPI 后端

1. 配置关键环境变量（建议在 `deploy/.env` 中写入）：
   - `PG_PASSWORD`：强随机 PostgreSQL 密码
   - `APP_SECRET`：32 位以上 JWT / HMAC 签名密钥
   - `PUBLIC_BASE_URL=https://app.example.com`
   - `ADMIN_BASE_URL=https://admin.example.com`
   - `ENTRY_SHORT_BASE_URL=https://qr.example.com/g`
   - `CORS_ORIGINS=https://app.example.com,https://admin.example.com`
   - `SUPERADMIN_USER` / `SUPERADMIN_PASS`：`/sys-admin` 运维台口令
   - `DASHSCOPE_API_KEY` / `GEMINI_API_KEY`（选填）：**上线前务必在阿里云百炼 / Google AI 控制台设置日消费上限告警，系统内置 20 次/小时/IP 软限流兜底。**
2. 启动容器并初始化种子数据：
```bash
cd deploy
docker compose up -d --build
# 首次空库会自动通过 postgres_schema.sql + FastAPI lifespan 初始化 5 表与默认样板
```
3. 部署 Nginx：复制 [nginx.conf](nginx.conf) 至 `/etc/nginx/conf.d/akkk.conf`，放开 HTTPS 证书行后执行 `nginx -t && systemctl reload nginx`。

---

## 四、上线健康检查与运维命令

```bash
# 1. API 与模型配置可用性检查
curl -fsS https://app.example.com/api/h5/models | head -c 300

# 2. 贴纸 302 物理隔离短链校验（应返回 302 且 Location 指向 app.example.com/s/ro600）
curl -I https://qr.example.com/g/ro600?batch=RO-2026-CLIP

# 3. 商家后台媒体反代校验（确保 admin 下买家实拍凭证与步骤图不裂图）
curl -I https://admin.example.com/cdn/ro_s1_diagram.webp

# 4. 每日数据库备份（可配合 crontab）与 72h 隐私图片手工清理
bash deploy/backup_pg.sh
docker compose exec -T api python - <<'PY'
import asyncio
from app.core.database import AsyncSessionLocal
from app.services.maintenance_svc import purge_expired_unbound_uploads

async def main():
    async with AsyncSessionLocal() as db:
        print(await purge_expired_unbound_uploads(db))

asyncio.run(main())
PY
```

> **内置定时任务**：API 进程已内置后台协程，每 6 小时清理超 72 小时未绑定工单的孤儿照片；**每周一北京时间 09:00 后**自动向已配企微/飞书 Webhook 的商家群推送周报（含当周第 5/10 单实省达标赠 3,000 张贴纸续费提醒），按 ISO 周幂等防重复发送。
