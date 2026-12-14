#!/usr/bin/env bash
set -euo pipefail

BACKUP_ROOT="${BACKUP_ROOT:-/var/backups/akkk}"
RETENTION_DAYS=7
TS="$(date +%Y%m%d_%H%M%S)"

mkdir -p "$BACKUP_ROOT"
docker compose -f "$(dirname "$0")/docker-compose.yml" exec -T postgres \
  pg_dump -U akkk -Fc akkk > "$BACKUP_ROOT/akkk_${TS}.dump"

find "$BACKUP_ROOT" -name "akkk_*.dump" -mtime +"$RETENTION_DAYS" -delete
echo "Backup written cleanly to $BACKUP_ROOT/akkk_${TS}.dump"
