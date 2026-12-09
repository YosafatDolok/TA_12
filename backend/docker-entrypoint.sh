#!/bin/sh
set -e
mkdir -p /app/data storage/app/public/checks storage/framework/cache storage/framework/sessions storage/framework/views storage/logs
[ -f /app/data/database.sqlite ] || touch /app/data/database.sqlite
php artisan storage:link >/dev/null 2>&1 || true
php artisan migrate --force
exec php artisan serve --host=0.0.0.0 --port=8000
