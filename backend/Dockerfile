FROM php:8.4-cli
RUN apt-get update \
 && apt-get install -y --no-install-recommends unzip libzip-dev \
 && docker-php-ext-install zip \
 && rm -rf /var/lib/apt/lists/*
COPY --from=composer:2 /usr/bin/composer /usr/bin/composer
# Batas unggah PHP harus di atas batas validasi Laravel (10 MB)
RUN printf "upload_max_filesize=20M\npost_max_size=24M\nmemory_limit=256M\n" > /usr/local/etc/php/conf.d/uploads.ini
WORKDIR /app
COPY composer.json composer.lock ./
RUN composer install --no-dev --no-scripts --no-autoloader --prefer-dist --no-interaction
COPY . .
RUN composer dump-autoload --optimize --no-dev \
 && sed -i 's/\r$//' docker-entrypoint.sh \
 && chmod +x docker-entrypoint.sh
EXPOSE 8000
ENTRYPOINT ["./docker-entrypoint.sh"]
