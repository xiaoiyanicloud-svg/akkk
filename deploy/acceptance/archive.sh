#!/bin/sh
# 只在本机专用 pgcheck 容器里执行，已存在的还原库或归档绝不覆盖。
set -eu
umask 077
test "$POSTGRES_DB" = akkk_acceptance
test "$POSTGRES_USER" = akkk_check
export PGUSER=akkk_check
mkdir /var/lib/postgresql/acceptance-backup
cd /var/lib/postgresql/acceptance-backup
summary() {
  psql -X -v ON_ERROR_STOP=1 -At -d "$1" <<'SQL'
SELECT format('SELECT %L, count(*), md5(coalesce(string_agg(to_jsonb(t)::text,chr(10) ORDER BY to_jsonb(t)::text),'''')) FROM %I t;',tablename,tablename)
FROM pg_tables WHERE schemaname='public' ORDER BY tablename
\gexec
SQL
}
summary akkk_acceptance > source.txt
test "$(wc -l < source.txt)" -eq 18
pg_dump -Fc -f synthetic.dump akkk_acceptance
pg_restore --list synthetic.dump > objects.txt
createdb akkk_restored
pg_restore --exit-on-error --single-transaction -d akkk_restored synthetic.dump
summary akkk_restored > restored.txt
cmp source.txt restored.txt
cat restored.txt
echo 'PASS pg_dump + restore, 18/18 table counts and ordered JSON digests match'
