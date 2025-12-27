#!/bin/bash
set -e

# HedgeFundFlow Deployment Script
# Usage: ./scripts/deploy.sh [staging|production]

ENVIRONMENT=${1:-staging}
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

echo "🚀 Deploying HedgeFundFlow to $ENVIRONMENT"

# Validate environment
if [[ ! "$ENVIRONMENT" =~ ^(staging|production)$ ]]; then
    echo "❌ Error: Environment must be 'staging' or 'production'"
    exit 1
fi

# Load environment variables
if [ -f "$PROJECT_ROOT/.env.$ENVIRONMENT" ]; then
    echo "📦 Loading environment variables from .env.$ENVIRONMENT"
    export $(cat "$PROJECT_ROOT/.env.$ENVIRONMENT" | grep -v '^#' | xargs)
fi

# Check required tools
command -v docker >/dev/null 2>&1 || { echo "❌ Docker is required but not installed."; exit 1; }
command -v kubectl >/dev/null 2>&1 || { echo "❌ kubectl is required but not installed."; exit 1; }

# Build Docker images
echo "🔨 Building Docker images..."
cd "$PROJECT_ROOT"

docker-compose build --parallel

# Tag images for the environment
echo "🏷️  Tagging images for $ENVIRONMENT"
SERVICES=("api-gateway" "macro-engine" "rrg-service" "volsurface-service" "trade-constructor" "risk-engine" "data-ingestion" "auth-service" "frontend")

for SERVICE in "${SERVICES[@]}"; do
    docker tag "hff-$SERVICE:latest" "gcr.io/$GCP_PROJECT_ID/hff-$SERVICE:$ENVIRONMENT"
done

# Push images to registry
if [ "$ENVIRONMENT" = "production" ]; then
    read -p "⚠️  Are you sure you want to deploy to PRODUCTION? (yes/no): " confirm
    if [ "$confirm" != "yes" ]; then
        echo "❌ Deployment cancelled"
        exit 1
    fi
fi

echo "📤 Pushing images to container registry..."
for SERVICE in "${SERVICES[@]}"; do
    docker push "gcr.io/$GCP_PROJECT_ID/hff-$SERVICE:$ENVIRONMENT"
done

# Apply Kubernetes manifests
echo "☸️  Applying Kubernetes manifests..."
kubectl apply -f "$PROJECT_ROOT/infrastructure/kubernetes/base/namespace.yaml"
kubectl apply -f "$PROJECT_ROOT/infrastructure/kubernetes/base/configmap.yaml"
kubectl apply -f "$PROJECT_ROOT/infrastructure/kubernetes/overlays/$ENVIRONMENT/"

# Wait for rollout
echo "⏳ Waiting for rollout to complete..."
kubectl rollout status deployment/api-gateway -n hedgefundflow --timeout=5m
kubectl rollout status deployment/frontend -n hedgefundflow --timeout=5m

# Run health checks
echo "🏥 Running health checks..."
API_URL=$(kubectl get ingress -n hedgefundflow -o jsonpath='{.items[0].spec.rules[0].host}')

for i in {1..30}; do
    if curl -sf "https://$API_URL/health" > /dev/null; then
        echo "✅ Health check passed!"
        break
    fi
    echo "⏳ Waiting for services to be ready... ($i/30)"
    sleep 10
done

echo ""
echo "✅ Deployment to $ENVIRONMENT completed successfully!"
echo "🌐 Application URL: https://$API_URL"
echo ""
