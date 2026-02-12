# Deployment Guide

This guide covers deploying the Movie Recommender System in various environments.

## Prerequisites

- Python 3.9+
- PostgreSQL 12+
- Docker & Docker Compose (for containerized deployment)
- Git

## Local Development Setup

### 1. Clone and Install

```bash
# Clone repository
git clone <repository-url>
cd movie-recommender

# Create virtual environment
python -m venv .venv

# Activate virtual environment
# Windows
.venv\Scripts\activate
# Linux/Mac
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your settings
# Update DB_PASSWORD and other settings
```

### 3. Setup Database

```bash
# Create PostgreSQL database
createdb recommender_db

# Or using psql
psql -U postgres -c "CREATE DATABASE recommender_db;"
```

### 4. Run Setup Script

```bash
# This will:
# - Create database schema
# - Load data from CSV files
# - Create views
# - Train the model
python scripts/setup.py
```

### 5. Start API Server

```bash
# Development mode with auto-reload
python -m uvicorn api.main:app --reload --host 0.0.0.0 --port 8000

# Or using make
make run
```

### 6. Access API

- API: http://localhost:8000
- Swagger Docs: http://localhost:8000/api/v1/docs
- ReDoc: http://localhost:8000/api/v1/redoc

## Docker Deployment

### Development with Docker Compose

```bash
# Build images
docker-compose build

# Start services
docker-compose up -d

# Check logs
docker-compose logs -f

# Run setup (first time only)
docker-compose exec api python scripts/setup.py

# Stop services
docker-compose down
```

### Production Docker Compose

Create `docker-compose.prod.yml`:

```yaml
version: '3.8'

services:
  postgres:
    image: postgres:15-alpine
    container_name: recommender_db_prod
    environment:
      POSTGRES_DB: ${DB_NAME}
      POSTGRES_USER: ${DB_USER}
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    networks:
      - recommender_network
    restart: always

  api:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: recommender_api_prod
    environment:
      DB_HOST: postgres
      DB_NAME: ${DB_NAME}
      DB_USER: ${DB_USER}
      DB_PASSWORD: ${DB_PASSWORD}
      ENVIRONMENT: production
      LOG_LEVEL: INFO
    ports:
      - "8000:8000"
    depends_on:
      - postgres
    volumes:
      - ./models:/app/models
    networks:
      - recommender_network
    restart: always

volumes:
  postgres_data:

networks:
  recommender_network:
    driver: bridge
```

Deploy:

```bash
docker-compose -f docker-compose.prod.yml up -d
```

## Cloud Deployment

### AWS Deployment

#### Option 1: EC2 with Docker

1. **Launch EC2 Instance**
   - AMI: Ubuntu 22.04 LTS
   - Instance Type: t3.medium or larger
   - Security Group: Allow ports 22, 80, 443, 8000

2. **Install Docker**

```bash
# SSH into instance
ssh -i your-key.pem ubuntu@your-instance-ip

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker ubuntu

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
```

3. **Deploy Application**

```bash
# Clone repository
git clone <repository-url>
cd movie-recommender

# Configure environment
cp .env.example .env
nano .env  # Edit with production values

# Start services
docker-compose -f docker-compose.prod.yml up -d

# Run setup
docker-compose exec api python scripts/setup.py
```

4. **Setup Nginx Reverse Proxy**

```bash
# Install Nginx
sudo apt update
sudo apt install nginx

# Configure Nginx
sudo nano /etc/nginx/sites-available/recommender
```

Nginx configuration:

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Enable and restart:

```bash
sudo ln -s /etc/nginx/sites-available/recommender /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

#### Option 2: AWS ECS (Elastic Container Service)

1. **Push Docker Image to ECR**

```bash
# Authenticate Docker to ECR
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <account-id>.dkr.ecr.us-east-1.amazonaws.com

# Build and tag image
docker build -t recommender-api .
docker tag recommender-api:latest <account-id>.dkr.ecr.us-east-1.amazonaws.com/recommender-api:latest

# Push image
docker push <account-id>.dkr.ecr.us-east-1.amazonaws.com/recommender-api:latest
```

2. **Create RDS PostgreSQL Instance**
   - Engine: PostgreSQL 15
   - Instance Class: db.t3.medium
   - Storage: 20GB SSD
   - Enable automated backups

3. **Create ECS Task Definition**

```json
{
  "family": "recommender-api",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "512",
  "memory": "1024",
  "containerDefinitions": [
    {
      "name": "api",
      "image": "<account-id>.dkr.ecr.us-east-1.amazonaws.com/recommender-api:latest",
      "portMappings": [
        {
          "containerPort": 8000,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {"name": "DB_HOST", "value": "your-rds-endpoint"},
        {"name": "DB_NAME", "value": "recommender_db"},
        {"name": "ENVIRONMENT", "value": "production"}
      ],
      "secrets": [
        {"name": "DB_PASSWORD", "valueFrom": "arn:aws:secretsmanager:..."}
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/recommender-api",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "ecs"
        }
      }
    }
  ]
}
```

4. **Create ECS Service with Load Balancer**

### Google Cloud Platform (GCP)

#### Cloud Run Deployment

1. **Build and Push to Container Registry**

```bash
# Configure gcloud
gcloud auth configure-docker

# Build image
docker build -t gcr.io/your-project-id/recommender-api .

# Push image
docker push gcr.io/your-project-id/recommender-api
```

2. **Create Cloud SQL PostgreSQL Instance**

```bash
gcloud sql instances create recommender-db \
    --database-version=POSTGRES_15 \
    --tier=db-f1-micro \
    --region=us-central1
```

3. **Deploy to Cloud Run**

```bash
gcloud run deploy recommender-api \
    --image gcr.io/your-project-id/recommender-api \
    --platform managed \
    --region us-central1 \
    --allow-unauthenticated \
    --set-env-vars DB_HOST=/cloudsql/your-project:us-central1:recommender-db \
    --add-cloudsql-instances your-project:us-central1:recommender-db
```

### Azure Deployment

#### Azure Container Instances

1. **Create Azure Container Registry**

```bash
az acr create --resource-group myResourceGroup \
    --name myregistry --sku Basic

# Build and push
az acr build --registry myregistry \
    --image recommender-api:latest .
```

2. **Create Azure Database for PostgreSQL**

```bash
az postgres server create \
    --resource-group myResourceGroup \
    --name recommender-db \
    --location eastus \
    --admin-user myadmin \
    --admin-password <password> \
    --sku-name B_Gen5_1
```

3. **Deploy Container**

```bash
az container create \
    --resource-group myResourceGroup \
    --name recommender-api \
    --image myregistry.azurecr.io/recommender-api:latest \
    --dns-name-label recommender-api \
    --ports 8000 \
    --environment-variables \
        DB_HOST=recommender-db.postgres.database.azure.com \
        DB_NAME=recommender_db
```

## Kubernetes Deployment

### Prerequisites

- Kubernetes cluster (EKS, GKE, AKS, or local)
- kubectl configured
- Helm (optional)

### 1. Create Kubernetes Manifests

**namespace.yaml**:
```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: recommender
```

**configmap.yaml**:
```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: recommender-config
  namespace: recommender
data:
  DB_HOST: postgres-service
  DB_NAME: recommender_db
  DB_PORT: "5432"
  API_PORT: "8000"
  LOG_LEVEL: INFO
```

**secret.yaml**:
```yaml
apiVersion: v1
kind: Secret
metadata:
  name: recommender-secrets
  namespace: recommender
type: Opaque
stringData:
  DB_PASSWORD: your-secure-password
  DB_USER: postgres
```

**postgres-deployment.yaml**:
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: postgres
  namespace: recommender
spec:
  replicas: 1
  selector:
    matchLabels:
      app: postgres
  template:
    metadata:
      labels:
        app: postgres
    spec:
      containers:
      - name: postgres
        image: postgres:15-alpine
        ports:
        - containerPort: 5432
        env:
        - name: POSTGRES_DB
          valueFrom:
            configMapKeyRef:
              name: recommender-config
              key: DB_NAME
        - name: POSTGRES_USER
          valueFrom:
            secretKeyRef:
              name: recommender-secrets
              key: DB_USER
        - name: POSTGRES_PASSWORD
          valueFrom:
            secretKeyRef:
              name: recommender-secrets
              key: DB_PASSWORD
        volumeMounts:
        - name: postgres-storage
          mountPath: /var/lib/postgresql/data
      volumes:
      - name: postgres-storage
        persistentVolumeClaim:
          claimName: postgres-pvc
---
apiVersion: v1
kind: Service
metadata:
  name: postgres-service
  namespace: recommender
spec:
  selector:
    app: postgres
  ports:
  - port: 5432
    targetPort: 5432
```

**api-deployment.yaml**:
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: recommender-api
  namespace: recommender
spec:
  replicas: 3
  selector:
    matchLabels:
      app: recommender-api
  template:
    metadata:
      labels:
        app: recommender-api
    spec:
      containers:
      - name: api
        image: your-registry/recommender-api:latest
        ports:
        - containerPort: 8000
        envFrom:
        - configMapRef:
            name: recommender-config
        - secretRef:
            name: recommender-secrets
        livenessProbe:
          httpGet:
            path: /api/v1/health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /api/v1/health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
        resources:
          requests:
            memory: "512Mi"
            cpu: "250m"
          limits:
            memory: "1Gi"
            cpu: "500m"
---
apiVersion: v1
kind: Service
metadata:
  name: recommender-api-service
  namespace: recommender
spec:
  type: LoadBalancer
  selector:
    app: recommender-api
  ports:
  - port: 80
    targetPort: 8000
```

### 2. Deploy to Kubernetes

```bash
# Create namespace
kubectl apply -f namespace.yaml

# Create config and secrets
kubectl apply -f configmap.yaml
kubectl apply -f secret.yaml

# Deploy database
kubectl apply -f postgres-deployment.yaml

# Deploy API
kubectl apply -f api-deployment.yaml

# Check status
kubectl get pods -n recommender
kubectl get services -n recommender
```

## Monitoring Setup

### Prometheus & Grafana

1. **Install Prometheus**

```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm install prometheus prometheus-community/prometheus -n monitoring
```

2. **Install Grafana**

```bash
helm repo add grafana https://grafana.github.io/helm-charts
helm install grafana grafana/grafana -n monitoring
```

3. **Configure Metrics Endpoint**

Add to `api/main.py`:

```python
from prometheus_client import make_asgi_app

# Mount Prometheus metrics
metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)
```

## SSL/TLS Setup

### Let's Encrypt with Certbot

```bash
# Install Certbot
sudo apt install certbot python3-certbot-nginx

# Obtain certificate
sudo certbot --nginx -d your-domain.com

# Auto-renewal
sudo certbot renew --dry-run
```

## Backup Strategy

### Database Backups

```bash
# Manual backup
pg_dump -U postgres -d recommender_db > backup_$(date +%Y%m%d).sql

# Automated backup script
#!/bin/bash
BACKUP_DIR="/backups"
DATE=$(date +%Y%m%d_%H%M%S)
pg_dump -U postgres -d recommender_db | gzip > $BACKUP_DIR/backup_$DATE.sql.gz

# Keep only last 7 days
find $BACKUP_DIR -name "backup_*.sql.gz" -mtime +7 -delete
```

### Model Backups

```bash
# Backup models directory
tar -czf models_backup_$(date +%Y%m%d).tar.gz models/
```

## Troubleshooting

### Common Issues

1. **Database Connection Failed**
   - Check PostgreSQL is running
   - Verify credentials in .env
   - Check firewall rules

2. **Model Not Loading**
   - Ensure model file exists: `ls -la models/svd_model.pkl`
   - Retrain model: `python models/train_model.py`

3. **API Not Starting**
   - Check port availability: `netstat -an | grep 8000`
   - Review logs: `docker-compose logs api`

4. **Out of Memory**
   - Increase container memory limits
   - Reduce SVD components
   - Optimize batch sizes

## Performance Tuning

### Database Optimization

```sql
-- Analyze tables
ANALYZE users;
ANALYZE movies;
ANALYZE ratings;

-- Vacuum
VACUUM ANALYZE;

-- Check index usage
SELECT * FROM pg_stat_user_indexes;
```

### API Optimization

- Enable response caching
- Use connection pooling
- Implement rate limiting
- Add CDN for static content

## Security Checklist

- [ ] Change default passwords
- [ ] Enable SSL/TLS
- [ ] Implement authentication
- [ ] Set up firewall rules
- [ ] Enable database encryption
- [ ] Regular security updates
- [ ] Implement rate limiting
- [ ] Set up monitoring alerts
- [ ] Regular backups
- [ ] Audit logging

## Maintenance

### Regular Tasks

- **Daily**: Check logs and metrics
- **Weekly**: Review performance, backup verification
- **Monthly**: Security updates, model retraining
- **Quarterly**: Capacity planning, cost optimization
