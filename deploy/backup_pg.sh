#!/usr/bin/env bash
set -euo pipefail
umask 077

BACKUP_ROOT="${BACKUP_ROOT:-/var/backups/akkk}"
RETENTION_DAYS=7
TS="$(date +%Y%m%d_%H%M%S)"

mkdir -p "$BACKUP_ROOT"
compose=(docker compose -f "$(dirname "$0")/docker-compose.yml")
temp=$(mktemp "$BACKUP_ROOT/.akkk_XXXXXX")
trap 'rm -f -- "$temp"' EXIT
"${compose[@]}" exec -T postgres pg_dump -U akkk -Fc akkk > "$temp"
"${compose[@]}" exec -T postgres pg_restore --list < "$temp" >/dev/null
mv -- "$temp" "$BACKUP_ROOT/akkk_${TS}.dump"

find "$BACKUP_ROOT" -name "akkk_*.dump" -mtime +"$RETENTION_DAYS" -delete
echo "Backup written cleanly to $BACKUP_ROOT/akkk_${TS}.dump"
