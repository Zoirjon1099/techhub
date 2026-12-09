#!/usr/bin/env bash
# TechHub — Ubuntu 22.04/24.04 VPS avtomatik sozlash skripti.
# Ishlatish (loyiha serverga /var/www/techhub ga yuklangandan so'ng, sudo huquqli foydalanuvchi bilan):
#   DOMAIN=techhub.uz EMAIL=admin@techhub.uz bash deploy/deploy.sh
set -euo pipefail

: "${DOMAIN:?DOMAIN o'zgaruvchisi kerak (masalan techhub.uz)}"
: "${EMAIL:?EMAIL o'zgaruvchisi kerak (Certbot uchun)}"
APP_DIR=/var/www/techhub
DEPLOY_USER="${DEPLOY_USER:-$USER}"
DB_NAME=techhub_db
DB_USER=techhub_user

cd "$APP_DIR"

echo "==> 1. Paketlarni o'rnatish"
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3-pip python3-venv python3-dev libpq-dev postgresql postgresql-contrib nginx curl git certbot python3-certbot-nginx ufw

echo "==> 2. Firewall"
sudo ufw allow OpenSSH
sudo ufw allow 'Nginx Full'
sudo ufw --force enable

echo "==> 3. PostgreSQL (parol .env da bo'lmasa avtomatik yaratiladi)"
if [ ! -f .env ]; then
  DB_PASSWORD="$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')"
  SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(60))')"
  cat > .env <<EOF
SECRET_KEY=$SECRET_KEY
DEBUG=False
DJANGO_SETTINGS_MODULE=config.settings.production

ALLOWED_HOSTS=$DOMAIN,www.$DOMAIN
CORS_ALLOWED_ORIGINS=https://$DOMAIN,https://www.$DOMAIN
CSRF_TRUSTED_ORIGINS=https://$DOMAIN,https://www.$DOMAIN
SECURE_SSL_REDIRECT=False

DB_NAME=$DB_NAME
DB_USER=$DB_USER
DB_PASSWORD=$DB_PASSWORD
DB_HOST=127.0.0.1
DB_PORT=5432
EOF
  chmod 600 .env
fi
set -a; . ./.env; set +a

sudo -u postgres psql -v ON_ERROR_STOP=1 <<SQL
DO \$\$ BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = '$DB_USER') THEN
    CREATE USER $DB_USER WITH PASSWORD '$DB_PASSWORD';
  ELSE
    ALTER USER $DB_USER WITH PASSWORD '$DB_PASSWORD';
  END IF;
END \$\$;
ALTER ROLE $DB_USER SET client_encoding TO 'utf8';
ALTER ROLE $DB_USER SET default_transaction_isolation TO 'read committed';
ALTER ROLE $DB_USER SET timezone TO 'Asia/Tashkent';
SQL
sudo -u postgres psql -tc "SELECT 1 FROM pg_database WHERE datname='$DB_NAME'" | grep -q 1 \
  || sudo -u postgres createdb -O "$DB_USER" "$DB_NAME"
sudo -u postgres psql -d "$DB_NAME" -c "GRANT ALL ON SCHEMA public TO $DB_USER;"

echo "==> 4. Python muhiti va Django"
python3 -m venv venv
./venv/bin/pip install --upgrade pip
./venv/bin/pip install -r requirements.txt
mkdir -p media staticfiles
./venv/bin/python manage.py migrate --noinput
./venv/bin/python manage.py collectstatic --noinput
sudo chown -R "$DEPLOY_USER":www-data "$APP_DIR"
sudo chmod -R 775 media
sudo chmod -R 755 staticfiles frontend

echo "==> 5. Gunicorn + systemd"
sudo cp deploy/techhub.socket /etc/systemd/system/techhub.socket
sed "s/__DEPLOY_USER__/$DEPLOY_USER/" deploy/gunicorn.service | sudo tee /etc/systemd/system/techhub.service >/dev/null
sudo systemctl daemon-reload
sudo systemctl enable --now techhub.socket
sudo systemctl enable techhub.service
sudo systemctl restart techhub.service

echo "==> 6. Nginx"
sed "s/__DOMAIN__/$DOMAIN/g" deploy/nginx_techhub.conf | sudo tee /etc/nginx/sites-available/techhub >/dev/null
sudo ln -sf /etc/nginx/sites-available/techhub /etc/nginx/sites-enabled/techhub
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl restart nginx

echo "==> 7. Certbot (HTTPS)"
sudo certbot --nginx -d "$DOMAIN" -d "www.$DOMAIN" --non-interactive --agree-tos -m "$EMAIL" --redirect
sed -i 's/^SECURE_SSL_REDIRECT=.*/SECURE_SSL_REDIRECT=True/' .env
sudo systemctl restart techhub.service
sudo certbot renew --dry-run

echo "==> 8. Kunlik zaxira (03:00)"
sudo mkdir -p /var/backups/techhub
sudo chown "$DEPLOY_USER":"$DEPLOY_USER" /var/backups/techhub
chmod +x deploy/backup_db.sh
( crontab -l 2>/dev/null | grep -v backup_db.sh; echo "0 3 * * * $APP_DIR/deploy/backup_db.sh" ) | crontab -

echo "==> Tayyor: https://$DOMAIN/"
echo "Superuser yaratish: cd $APP_DIR && ./venv/bin/python manage.py createsuperuser"
