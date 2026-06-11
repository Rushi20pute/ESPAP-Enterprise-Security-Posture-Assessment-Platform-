# SentinelX Deployment Guide

## Docker Deployment (Recommended)

SentinelX ships with a production-ready Docker Compose configuration. The stack includes four services: the FastAPI backend, the React frontend (served via Nginx), PostgreSQL, and Redis.

### Prerequisites

- Docker Engine 24+
- Docker Compose v2.20+
- 2 GB RAM minimum (4 GB recommended)
- Ports 80, 443, and 8000 available (or configure custom ports)

### Configuration

Copy the example environment file and customize it for your deployment:

```bash
cp .env.example .env
```

Key environment variables:

```env
# Database
POSTGRES_USER=sentinelx
POSTGRES_PASSWORD=<generate-strong-password>
POSTGRES_DB=sentinelx
DATABASE_URL=postgresql://sentinelx:${POSTGRES_PASSWORD}@postgres:5432/sentinelx

# Redis
REDIS_URL=redis://redis:6379/0

# Auth
JWT_SECRET_KEY=<generate-256-bit-secret>
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
REFRESH_TOKEN_EXPIRE_DAYS=7

# Rate Limiting
RATE_LIMIT_ENABLED=true
RATE_LIMIT_REQUESTS=100
RATE_LIMIT_WINDOW_SECONDS=60

# Frontend
FRONTEND_URL=https://sentinelx.yourdomain.com

# Logging
LOG_LEVEL=INFO
AUDIT_LOG_ENABLED=true
```

### Starting the Stack

```bash
# Build and start all services
docker-compose up -d --build

# View logs
docker-compose logs -f

# Check service health
docker-compose ps
```

### Database Migrations

Migrations run automatically on startup via Alembic. To run them manually:

```bash
docker-compose exec backend alembic upgrade head
```

### Creating an Admin User

```bash
docker-compose exec backend python -m app.cli create-admin \
  --email admin@example.com \
  --password <strong-password>
```

## Production Considerations

### TLS Termination

Deploy a reverse proxy (Nginx or Caddy) in front of the Docker host to handle TLS termination:

```nginx
# /etc/nginx/sites-available/sentinelx
server {
    listen 443 ssl http2;
    server_name sentinelx.yourdomain.com;

    ssl_certificate /etc/letsencrypt/live/sentinelx.yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/sentinelx.yourdomain.com/privkey.pem;

    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location / {
        proxy_pass http://127.0.0.1:3000;
        proxy_set_header Host $host;
    }
}
```

### Database Backups

Configure automated PostgreSQL backups using `pg_dump`:

```bash
# crontab entry (daily at 2 AM)
0 2 * * * docker-compose exec -T postgres pg_dump -U sentinelx sentinelx | gzip > /backups/sentinelx_$(date +\%Y\%m\%d).sql.gz
```

### Monitoring

- **Health Checks**: Each service exposes a `/health` endpoint. Configure your orchestrator or monitoring tool to poll these.
- **Metrics**: Prometheus metrics are exposed on the backend at `/metrics` when `METRICS_ENABLED=true`.
- **Log Aggregation**: Container logs are output in JSON format. Ship them to your preferred log aggregator (ELK, Grafana Loki, Datadog).

### Scaling

The backend is stateless and can be horizontally scaled. Use a Redis-backed rate limiter and session store to maintain state across instances. Place a load balancer (HAProxy, Nginx, or AWS ALB) in front of multiple backend containers:

```yaml
# docker-compose.override.yml for multi-instance
services:
  backend:
    deploy:
      replicas: 3
```

## Kubernetes Deployment

A Helm chart is available in the `deploy/helm/` directory for Kubernetes deployments:

```bash
helm install sentinelx ./deploy/helm/sentinelx \
  --set postgres.password=<password> \
  --set jwt.secretKey=<secret> \
  --set ingress.hostname=sentinelx.yourdomain.com
```

## Environment Matrix

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| DATABASE_URL | Yes | — | PostgreSQL connection string |
| REDIS_URL | Yes | — | Redis connection string |
| JWT_SECRET_KEY | Yes | — | HMAC signing key (256-bit minimum) |
| JWT_ALGORITHM | No | HS256 | JWT signing algorithm |
| ACCESS_TOKEN_EXPIRE_MINUTES | No | 60 | Token TTL |
| REFRESH_TOKEN_EXPIRE_DAYS | No | 7 | Refresh token TTL |
| LOG_LEVEL | No | INFO | Backend log level |
| CORS_ORIGINS | No | * | Allowed CORS origins |
| RATE_LIMIT_ENABLED | No | true | Enable rate limiting |
| METRICS_ENABLED | No | false | Enable Prometheus metrics |
| AUDIT_LOG_ENABLED | No | true | Enable audit logging |
