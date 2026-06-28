# Deployment: Hetzner VPS + Docker Compose

This guide deploys the MVP to one Hetzner Cloud server using Docker Compose.

## Server baseline

- Ubuntu 24.04 LTS
- 2 vCPU / 4 GB RAM or better
- Primary IPv4 enabled
- Firewall allows only inbound TCP `22`, `80`, and `443`
- No extra volume required for the MVP

## DNS

Create these DNS records before starting Caddy:

```text
example.com        A    <server-ipv4>
files.example.com  A    <server-ipv4>
```

Use your real app domain in place of `example.com`.

## First server setup

SSH into the server:

```bash
ssh -i ~/.ssh/hetzner_web_image_optimizer root@<server-ipv4>
```

Install Docker:

```bash
apt update && apt upgrade -y
apt install -y git curl ufw ca-certificates
curl -fsSL https://get.docker.com | sh
docker --version
docker compose version
```

Enable the host firewall:

```bash
ufw allow OpenSSH
ufw allow 80/tcp
ufw allow 443/tcp
ufw --force enable
ufw status
```

Clone the repo:

```bash
mkdir -p /opt/apps
cd /opt/apps
git clone https://github.com/suulola/web-image-optimizer.git web-image-optimizer
cd web-image-optimizer
```

## Production configuration

Create the Caddyfile from the example:

```bash
cp Caddyfile.example Caddyfile
```

Create the production environment file:

```bash
cp .env.prod.example .env.prod
nano .env.prod
```

Set at minimum:

```env
APP_DOMAIN=example.com
FILES_DOMAIN=files.example.com
ACME_EMAIL=admin@example.com
S3_PUBLIC_ENDPOINT_URL=https://files.example.com
S3_ACCESS_KEY_ID=<random-access-key>
S3_SECRET_ACCESS_KEY=<random-secret>
SESSION_HASH_SECRET=<random-secret>
```

Generate secrets on the server:

```bash
openssl rand -hex 24
openssl rand -hex 48
```

## Start production

```bash
docker compose --env-file .env.prod -f docker-compose.prod.yml up -d --build
```

Check status:

```bash
docker compose --env-file .env.prod -f docker-compose.prod.yml ps
docker compose --env-file .env.prod -f docker-compose.prod.yml logs -f caddy
docker compose --env-file .env.prod -f docker-compose.prod.yml logs -f api
```

Verify:

```text
https://example.com
https://example.com/health/ready
https://example.com/api/v1/docs
```

Then run the full app flow:

```text
upload → configure → process → results → download ZIP
```

Download links should use:

```text
https://files.example.com/...
```

not:

```text
http://minio:9000/...
```

## Update deployment

```bash
cd /opt/apps/web-image-optimizer
git pull
docker compose --env-file .env.prod -f docker-compose.prod.yml up -d --build
docker image prune -f
```

## Operations

View logs:

```bash
docker compose --env-file .env.prod -f docker-compose.prod.yml logs --tail=100 api
docker compose --env-file .env.prod -f docker-compose.prod.yml logs --tail=100 worker
docker compose --env-file .env.prod -f docker-compose.prod.yml logs --tail=100 web
```

Restart:

```bash
docker compose --env-file .env.prod -f docker-compose.prod.yml restart
```

Check disk:

```bash
df -h
docker system df
```

For the MVP, Redis and MinIO data are temporary job/session artifacts. If the
server is lost, active jobs and temporary downloads are lost, but users can
upload again.
