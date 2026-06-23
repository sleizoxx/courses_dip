# Deploy Django to FASTPANEL

This project is ready to run with PostgreSQL through `DATABASE_URL`.

## Server stack

- Ubuntu VPS
- FASTPANEL
- PostgreSQL database
- Python virtual environment
- Gunicorn
- Nginx proxy from FASTPANEL

## Environment

Set these variables on the server before running Django:

```bash
export DJANGO_SECRET_KEY="replace-with-long-secret"
export DJANGO_DEBUG="false"
export DJANGO_ALLOWED_HOSTS="example.com,www.example.com,server-ip"
export DJANGO_CSRF_TRUSTED_ORIGINS="https://example.com,https://www.example.com"
export DATABASE_URL="postgres://db_user:db_password@127.0.0.1:5432/db_name"
```

## Commands

```bash
python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py loaddata data_backup_2026-06-21.json
python manage.py collectstatic --noinput
python manage.py createsuperuser
gunicorn config.wsgi:application --bind 127.0.0.1:8001
```

## Gunicorn service

Create `/etc/systemd/system/courses-django.service`:

```ini
[Unit]
Description=Courses Django app
After=network.target

[Service]
User=site-user
Group=site-user
WorkingDirectory=/var/www/example.com/data/courses_dip
Environment="DJANGO_SECRET_KEY=replace-with-long-secret"
Environment="DJANGO_DEBUG=false"
Environment="DJANGO_ALLOWED_HOSTS=example.com,www.example.com,server-ip"
Environment="DJANGO_CSRF_TRUSTED_ORIGINS=https://example.com,https://www.example.com"
Environment="DATABASE_URL=postgres://db_user:db_password@127.0.0.1:5432/db_name"
ExecStart=/var/www/example.com/data/courses_dip/venv/bin/gunicorn config.wsgi:application --workers 2 --bind 127.0.0.1:8001
Restart=always

[Install]
WantedBy=multi-user.target
```

Then run:

```bash
sudo systemctl daemon-reload
sudo systemctl enable courses-django
sudo systemctl start courses-django
sudo systemctl status courses-django
```

## FASTPANEL site settings

- Site root: project directory or empty static directory.
- Proxy requests to: `http://127.0.0.1:8001`
- Static files alias: `/static/` -> `staticfiles/`
- Media files alias: `/media/` -> `media/`
- Enable Let's Encrypt SSL.

## Backup before diploma

```bash
pg_dump "$DATABASE_URL" > backup-before-diploma.sql
tar -czf media-before-diploma.tar.gz media
```
