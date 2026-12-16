#!/usr/bin/env bash
# Render build skripti
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py migrate --noinput
python manage.py ensure_admin
if [ "${SEED_DEMO:-}" = "1" ]; then
  python manage.py seed_techhub
fi
# Bir martalik: katalogga yangi mahsulotlar (nomi borlariga tegilmaydi)
python manage.py add_products
