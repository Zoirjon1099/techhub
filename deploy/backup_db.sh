#!/usr/bin/env bash
# Kunlik PostgreSQL zaxira nusxasi. Parol /var/www/techhub/.env dan o'qiladi (cron qatoriga yozilmaydi).
set -euo pipefail

APP_DIR=/var/www/techhub
BACKUP_DIR=/var/backups/techhub
set -a; . "$APP_DIR/.env"; set +a

mkdir -p "$BACKUP_DIR"
PGPASSWORD="$DB_PASSWORD" pg_dump -U "$DB_USER" -h "$DB_HOST" -p "${DB_PORT:-5432}" "$DB_NAME" \
  | gzip > "$BACKUP_DIR/techhub_$(date +%Y%m%d).sql.gz"

find "$BACKUP_DIR" -name "*.sql.gz" -mtime +14 -delete
