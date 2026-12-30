---
name: 🐳 Docker & Cloud Deployment
about: Containerize app and deploy to AWS/GCP/Azure
title: "Dockerize application and set up cloud deployment"
labels: enhancement, devops, deployment, priority-medium
assignees: ''
---

## 📋 Description

Containerize the application with Docker and set up automated deployment to a cloud platform (AWS, GCP, or Azure).

## 🔍 Current State

- Runs locally only (not production-ready)
- Manual setup required (Python, Node.js, dependencies)
- No CI/CD pipeline
- No scalability (single server)

## 💡 Proposed Solution

### Docker Containerization

**Multi-stage build for backend:**
```dockerfile
# Backend Dockerfile
FROM python:3.11-slim as builder

WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

FROM python:3.11-slim
WORKDIR /app
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY backend/ .

# Install PaddleOCR dependencies
RUN apt-get update && apt-get install -y \
    libgomp1 \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    && rm -rf /var/lib/apt/lists/*

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Frontend Dockerfile:**
```dockerfile
# Frontend Dockerfile
FROM node:18-alpine as builder

WORKDIR /app
COPY frontend/package*.json ./
RUN npm ci

COPY frontend/ .
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
```

**Docker Compose for local development:**
```yaml
version: '3.8'

services:
  backend:
    build: 
      context: .
      dockerfile: Dockerfile.backend
    ports:
      - "8000:8000"
    volumes:
      - ./backend:/app
      - uploads:/app/uploads
    environment:
      - DATABASE_URL=postgresql://user:pass@db:5432/invoicedb
    depends_on:
      - db
      - redis

  frontend:
    build:
      context: .
      dockerfile: Dockerfile.frontend
    ports:
      - "3000:80"
    depends_on:
      - backend

  db:
    image: postgres:15-alpine
    environment:
      POSTGRES_USER: user
      POSTGRES_PASSWORD: pass
      POSTGRES_DB: invoicedb
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

volumes:
  postgres_data:
  uploads:
```

## 🚀 Deployment Options

### Option 1: AWS (Recommended)

**Services:**
- **ECS (Fargate)** - Run Docker containers without managing servers
- **RDS PostgreSQL** - Managed database
- **S3** - Store uploaded invoices
- **CloudFront** - CDN for frontend
- **Route 53** - Domain management
- **ACM** - SSL certificates (free)

**Cost estimate:**
- ECS Fargate: $30/month (0.25 vCPU, 0.5GB)
- RDS db.t3.micro: $15/month
- S3: $1/month (10GB)
- **Total: ~$50/month**

### Option 2: Google Cloud Platform

**Services:**
- **Cloud Run** - Fully managed containers (auto-scaling)
- **Cloud SQL** - Managed PostgreSQL
- **Cloud Storage** - File storage
- **Cloud CDN** - Content delivery

**Cost estimate:**
- Cloud Run: $20/month (similar to AWS)
- Cloud SQL: $15/month
- **Total: ~$40/month**

### Option 3: Azure

**Services:**
- **Container Instances** - Serverless containers
- **Azure Database for PostgreSQL** - Managed DB
- **Blob Storage** - File storage
- **Azure CDN** - Content delivery

### Option 4: Budget Options

**Render.com (Free tier):**
- Free for 1 web service + PostgreSQL
- Auto-deploy from GitHub
- SSL included
- **Cost: $0/month** (sleeps after inactivity)

**Railway.app:**
- $5/month for hobby plan
- PostgreSQL included
- GitHub auto-deploy

**Fly.io:**
- Free tier: 3 shared-cpu VMs
- Postgres: $3/month

## 🛠️ Implementation Steps

### 1. Dockerization (1 week)

- [ ] Write Dockerfile for backend
- [ ] Write Dockerfile for frontend
- [ ] Create docker-compose.yml
- [ ] Test locally with `docker-compose up`
- [ ] Optimize image sizes (multi-stage builds)
- [ ] Add .dockerignore files

### 2. CI/CD Pipeline (1 week)

**GitHub Actions workflow:**
```yaml
# .github/workflows/deploy.yml
name: Deploy to Production

on:
  push:
    branches: [main]

jobs:
  build-and-deploy:
    runs-on: ubuntu-latest
    
    steps:
      - uses: actions/checkout@v3
      
      - name: Build backend image
        run: docker build -t backend:latest -f Dockerfile.backend .
      
      - name: Build frontend image
        run: docker build -t frontend:latest -f Dockerfile.frontend .
      
      - name: Run tests
        run: |
          docker run backend:latest pytest tests/ -v
      
      - name: Push to ECR (AWS)
        run: |
          aws ecr get-login-password | docker login --username AWS --password-stdin $ECR_REGISTRY
          docker tag backend:latest $ECR_REGISTRY/backend:latest
          docker push $ECR_REGISTRY/backend:latest
      
      - name: Deploy to ECS
        run: |
          aws ecs update-service --cluster invoice-cluster --service backend --force-new-deployment
```

### 3. Infrastructure as Code (Terraform) (1 week)

```hcl
# terraform/main.tf

resource "aws_ecs_cluster" "invoice_cluster" {
  name = "invoice-intelligence-cluster"
}

resource "aws_ecs_task_definition" "backend" {
  family                   = "backend"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = "256"
  memory                   = "512"

  container_definitions = jsonencode([{
    name  = "backend"
    image = "${aws_ecr_repository.backend.repository_url}:latest"
    portMappings = [{
      containerPort = 8000
      protocol      = "tcp"
    }]
    environment = [
      { name = "DATABASE_URL", value = "postgresql://..." }
    ]
  }])
}

resource "aws_rds_cluster" "postgres" {
  cluster_identifier = "invoice-db"
  engine            = "aurora-postgresql"
  master_username   = "admin"
  master_password   = var.db_password
}
```

### 4. Monitoring & Logging (3 days)

- **CloudWatch** (AWS) or **Cloud Logging** (GCP)
- **Sentry** for error tracking
- **Prometheus + Grafana** for metrics
- **Healthcheck endpoints**: `/health`, `/readiness`

### 5. Environment Configuration (2 days)

```bash
# .env.production
DATABASE_URL=postgresql://user:pass@rds.amazonaws.com:5432/invoicedb
REDIS_URL=redis://elasticache.amazonaws.com:6379
AWS_S3_BUCKET=invoice-uploads-prod
SECRET_KEY=<256-bit-secret>
ENVIRONMENT=production
```

### 6. Security Hardening (3 days)

- [ ] Enable HTTPS only (redirect HTTP → HTTPS)
- [ ] Set up WAF (Web Application Firewall)
- [ ] Enable database encryption at rest
- [ ] Rotate secrets (AWS Secrets Manager)
- [ ] Set up VPC with private subnets
- [ ] Enable DDoS protection (AWS Shield)
- [ ] Configure security groups (allow 443 only)

## 📚 Tech Stack Additions

- **Docker** - Containerization
- **Docker Compose** - Local orchestration
- **Terraform** - Infrastructure as Code
- **GitHub Actions** - CI/CD
- **AWS CLI / gcloud CLI** - Cloud management
- **nginx** - Reverse proxy for frontend

## 📊 Success Metrics

- **Build time** < 5 minutes
- **Deploy time** < 10 minutes (zero-downtime)
- **Uptime** > 99.9%
- **Image size** < 500MB (backend), < 50MB (frontend)
- **Cold start** < 2 seconds

## ⏱️ Effort Estimate

**Total: 3 weeks**
- Dockerization: 1 week
- CI/CD pipeline: 1 week
- Cloud infrastructure (Terraform): 1 week

## 🔗 Related Issues

- #4 (PostgreSQL - needed for production)
- #2 (Batch processing - needs Celery + Redis in Docker)
- #6 (Authentication - secrets management in cloud)

## 📋 Deployment Checklist

**Pre-deployment:**
- [ ] Choose cloud provider
- [ ] Set up account & billing
- [ ] Create Dockerfiles
- [ ] Test with docker-compose locally
- [ ] Write Terraform configs
- [ ] Set up CI/CD pipeline
- [ ] Configure environment variables
- [ ] Set up monitoring & logging

**Deployment:**
- [ ] Create cloud resources (Terraform apply)
- [ ] Push Docker images to registry
- [ ] Deploy backend service
- [ ] Deploy frontend to CDN
- [ ] Configure DNS records
- [ ] Enable SSL certificates
- [ ] Run smoke tests

**Post-deployment:**
- [ ] Monitor logs for errors
- [ ] Set up alerts (CPU > 80%, errors > 10/min)
- [ ] Configure auto-scaling
- [ ] Set up automated backups
- [ ] Document runbook for incidents
- [ ] Load test (100+ concurrent users)

## 🚨 Rollback Plan

```bash
# Rollback to previous version
aws ecs update-service \
  --cluster invoice-cluster \
  --service backend \
  --task-definition backend:previous-version

# Or via Terraform:
terraform apply -var="backend_image_tag=v1.2.3"
```

## 📖 Documentation

Create deployment guide in `docs/deployment.md`:
- Cloud provider setup
- Environment variables reference
- CI/CD pipeline explanation
- Troubleshooting common issues
- Cost optimization tips
