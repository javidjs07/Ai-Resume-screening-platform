# Deployment Guide

## Local Development (Docker Compose)

### Prerequisites
- Docker 24+
- Docker Compose v2+
- 4GB+ RAM (AI models require memory)

### Start everything with one command
```bash
git clone <repo-url>
cd resume-screening-platform
docker compose up --build
```

The first build downloads AI models (SpaCy, SentenceTransformers) and may take 5–10 minutes.
Subsequent starts are fast.

### Services started
| Service    | Port | URL |
|------------|------|-----|
| Frontend   | 3000 | http://localhost:3000 |
| Backend    | 8000 | http://localhost:8000 |
| PostgreSQL | 5432 | localhost:5432 |
| Redis      | 6379 | localhost:6379 |
| Prometheus | 9090 | http://localhost:9090 |
| Grafana    | 3001 | http://localhost:3001 |

### Verify services are healthy
```bash
docker compose ps
curl http://localhost:8000/health
```

---

## Production Deployment

### 1. Environment Configuration

Copy and edit the backend environment file:
```bash
cp backend/.env backend/.env.production
```

Required changes for production:
```env
ENVIRONMENT=production
SECRET_KEY=<generate with: python -c "import secrets; print(secrets.token_urlsafe(48))">
POSTGRES_PASSWORD=<strong-password>
ALLOWED_HOSTS=["yourdomain.com", "www.yourdomain.com"]
BACKEND_CORS_ORIGINS=["https://yourdomain.com"]
FIRST_SUPERUSER_PASSWORD=<strong-password>

# Optional: AWS S3 for file storage
USE_S3=true
AWS_ACCESS_KEY_ID=<your-key>
AWS_SECRET_ACCESS_KEY=<your-secret>
AWS_S3_BUCKET=your-resume-bucket
AWS_REGION=us-east-1
```

### 2. Docker Compose Production Overrides

Create `docker-compose.prod.yml`:
```yaml
version: '3.9'
services:
  backend:
    env_file: ./backend/.env.production
    restart: always
    deploy:
      resources:
        limits:
          memory: 2G
  frontend:
    environment:
      NEXT_PUBLIC_API_URL: https://api.yourdomain.com
  db:
    volumes:
      - /data/postgres:/var/lib/postgresql/data
```

Deploy:
```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

### 3. Nginx Reverse Proxy (recommended)

```nginx
server {
    listen 80;
    server_name yourdomain.com;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl http2;
    server_name yourdomain.com;

    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;

    # Frontend
    location / {
        proxy_pass http://localhost:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    # Backend API
    location /api/ {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        client_max_body_size 15M;
    }
}
```

### 4. Database Backups

```bash
# Backup
docker exec resume_db pg_dump -U postgres resume_screening > backup_$(date +%Y%m%d).sql

# Restore
docker exec -i resume_db psql -U postgres resume_screening < backup_20240101.sql
```

### 5. Scaling

For higher traffic, scale the backend workers:
```bash
docker compose up --scale backend=3 -d
```

Or use Gunicorn with multiple workers in production:
```dockerfile
CMD ["gunicorn", "app.main:app", "-w", "4", "-k", "uvicorn.workers.UvicornWorker", "--bind", "0.0.0.0:8000"]
```

---

## Kubernetes Deployment (Advanced)

Basic manifests are available in `docker/k8s/` for deploying to a Kubernetes cluster using Helm.

Key components:
- Deployment for backend (2 replicas)
- Deployment for frontend (2 replicas)
- StatefulSet for PostgreSQL with PVC
- StatefulSet for Redis
- HorizontalPodAutoscaler based on CPU/memory
- Ingress with TLS termination

---

## CI/CD with GitHub Actions

The pipeline in `.github/workflows/ci-cd.yml` runs:
1. **Lint** (ruff, ESLint) on every push/PR
2. **Test** (pytest with coverage) against ephemeral PostgreSQL + Redis
3. **Build Docker images** and push to GitHub Container Registry
4. **Deploy to staging** on `develop` branch push
5. **Deploy to production** on `main` branch push (requires manual approval)

Set these GitHub repository secrets:
```
GITHUB_TOKEN  (auto-provided)
STAGING_HOST
PRODUCTION_HOST
SSH_PRIVATE_KEY
```
