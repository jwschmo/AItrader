#!/bin/bash
# Quick service health check and test script

set -e

echo "🔍 Testing HedgeFundFlow Services"
echo "=================================="
echo ""

# Color codes
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Test function
test_service() {
    local service=$1
    local url=$2

    echo -n "Testing $service... "
    if response=$(curl -s -o /dev/null -w "%{http_code}" "$url" 2>/dev/null); then
        if [ "$response" = "200" ]; then
            echo -e "${GREEN}✓ OK${NC} (HTTP $response)"
            return 0
        else
            echo -e "${YELLOW}⚠ Warning${NC} (HTTP $response)"
            return 1
        fi
    else
        echo -e "${RED}✗ Failed${NC} (No response)"
        return 1
    fi
}

echo "1. Database Services"
echo "-------------------"
docker ps --format "table {{.Names}}\t{{.Status}}" | grep -E "postgres|timescaledb|redis" || echo "No database services running"
echo ""

echo "2. Application Services"
echo "----------------------"
test_service "Data Ingestion" "http://localhost:8006/health" || true
test_service "Macro Engine" "http://localhost:8001/health" || true
test_service "RRG Service" "http://localhost:8002/health" || true
echo ""

echo "3. API Endpoints (if services are running)"
echo "-----------------------------------------"

# Check if data ingestion is up
if curl -s http://localhost:8006/health > /dev/null 2>&1; then
    echo "✓ Data Ingestion API"
    echo "  - Latest VIX: curl http://localhost:8006/api/v1/vix/latest"
    echo "  - Ingest Prices: curl -X POST http://localhost:8006/api/v1/ingest/prices"
fi

# Check if macro engine is up
if curl -s http://localhost:8001/health > /dev/null 2>&1; then
    echo "✓ Macro Engine API"
    echo "  - Current Regime: curl http://localhost:8001/api/v1/regime/current"
fi

# Check if RRG is up
if curl -s http://localhost:8002/health > /dev/null 2>&1; then
    echo "✓ RRG Service API"
    echo "  - Current RRG: curl http://localhost:8002/api/v1/rrg/current"
    echo "  - Calculate: curl -X POST http://localhost:8002/api/v1/rrg/calculate"
fi

echo ""
echo "=================================="
echo "Test complete!"
