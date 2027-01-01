#!/usr/bin/env bash
set -euo pipefail

domain=bankruptcies.mrzeynalli.com
folder=$(cd "$(dirname "$0")" && pwd)
available=/etc/nginx/sites-available/$domain
enabled=/etc/nginx/sites-enabled/$domain

if [ -z "$(dig +short A "$domain" @1.1.1.1)" ]; then
    echo "$domain has no public DNS record yet. Add the A record and try again."
    exit 1
fi

echo "Starting the dashboard service"
cp "$folder/nl-bankrupt-dashboard.service" /etc/systemd/system/
systemctl daemon-reload
pkill -f '^\.venv/bin/python dashboard/server\.py' || true
systemctl enable nl-bankrupt-dashboard
systemctl restart nl-bankrupt-dashboard
curl -fsS --retry 10 --retry-delay 1 --retry-connrefused -o /dev/null http://127.0.0.1:8050/api/data

if [ ! -f "/etc/letsencrypt/live/$domain/fullchain.pem" ]; then
    echo "Requesting the certificate"
    cp "$folder/nginx-http.conf" "$available"
    ln -sfn "$available" "$enabled"
    nginx -t
    systemctl reload nginx
    certbot certonly --webroot -w /var/www/certbot -d "$domain" --non-interactive
fi

echo "Enabling HTTPS"
cat "$folder/nginx-http.conf" "$folder/nginx-https.conf" > "$available"
ln -sfn "$available" "$enabled"
if ! nginx -t; then
    rm "$enabled"
    echo "The nginx configuration failed, so the site was switched off. Other sites are not affected."
    exit 1
fi
systemctl reload nginx
echo "Live at https://$domain"
