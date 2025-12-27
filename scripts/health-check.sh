#!/bin/bash
# HedgeFundFlow Health Check Script
# Checks the health of all services

echo "================================================"
echo "HedgeFundFlow Health Check"
echo "================================================"
echo ""

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to check if a port is listening
check_port() {
    local port=$1
    netstat -tln 2>/dev/null | grep -q ":$port " && return 0 || return 1
}

# Function to check HTTP health endpoint
check_http_health() {
    local port=$1
    local name=$2

    if ! check_port $port; then
        echo -e "  ${RED}❌${NC} $name (Port $port) - Not running"
        return 1
    fi

    if curl -s http://localhost:$port/health > /dev/null 2>&1; then
        local status=$(curl -s http://localhost:$port/health | python3 -c "import sys, json; print(json.load(sys.stdin).get('status', 'unknown'))" 2>/dev/null || echo "unknown")
        if [ "$status" = "healthy" ]; then
            echo -e "  ${GREEN}✓${NC} $name (Port $port) - Healthy"
            return 0
        else
            echo -e "  ${YELLOW}⚠${NC}  $name (Port $port) - Responding but status: $status"
            return 1
        fi
    else
        echo -e "  ${YELLOW}⚠${NC}  $name (Port $port) - Port open but health check failed"
        return 1
    fi
}

# Check backend services
echo "Backend Services:"
echo ""

backend_healthy=0
backend_total=8

check_http_health 8001 "Macro Engine" && ((backend_healthy++))
check_http_health 8002 "Portfolio Service" && ((backend_healthy++))
check_http_health 8003 "Data Ingestion" && ((backend_healthy++))
check_http_health 8004 "Trade Constructor" && ((backend_healthy++))
check_http_health 8005 "Risk Engine" && ((backend_healthy++))
check_http_health 8006 "Vol Surface" && ((backend_healthy++))
check_http_health 8007 "Backtesting" && ((backend_healthy++))
check_http_health 8008 "Auth Service" && ((backend_healthy++))

echo ""
echo "Backend Status: $backend_healthy/$backend_total services healthy"
echo ""

# Check frontend
echo "Frontend:"
echo ""

if check_port 3001; then
    if curl -s http://localhost:3001 > /dev/null 2>&1; then
        echo -e "  ${GREEN}✓${NC} Next.js (Port 3001) - Running"
        frontend_healthy=1
    else
        echo -e "  ${YELLOW}⚠${NC}  Next.js (Port 3001) - Port open but not responding"
        frontend_healthy=0
    fi
else
    echo -e "  ${RED}❌${NC} Next.js (Port 3001) - Not running"
    frontend_healthy=0
fi

echo ""

# Check database
echo "Database:"
echo ""

if pg_isready -q 2>/dev/null; then
    echo -e "  ${GREEN}✓${NC} PostgreSQL - Running"

    # Try to connect to both databases
    if psql postgresql://postgres:changeme@localhost:5432/hedgefundflow -c "SELECT 1" > /dev/null 2>&1; then
        echo -e "  ${GREEN}✓${NC} Database 'hedgefundflow' - Accessible"
    else
        echo -e "  ${RED}❌${NC} Database 'hedgefundflow' - Connection failed"
    fi

    if psql postgresql://postgres:changeme@localhost:5432/timescale -c "SELECT 1" > /dev/null 2>&1; then
        echo -e "  ${GREEN}✓${NC} Database 'timescale' - Accessible"
    else
        echo -e "  ${RED}❌${NC} Database 'timescale' - Connection failed"
    fi
else
    echo -e "  ${RED}❌${NC} PostgreSQL - Not running"
fi

echo ""
echo "================================================"
echo "Summary"
echo "================================================"

total_healthy=$((backend_healthy + frontend_healthy))
total_services=$((backend_total + 1))

echo "Overall: $total_healthy/$total_services services operational"
echo ""

if [ $total_healthy -eq $total_services ]; then
    echo -e "${GREEN}✓ All systems operational${NC}"
    exit 0
elif [ $total_healthy -gt 0 ]; then
    echo -e "${YELLOW}⚠ Partial system availability${NC}"
    echo ""
    echo "Troubleshooting:"
    echo "  - Check logs: tail -f /tmp/*.log"
    echo "  - Restart services: ./scripts/start-backend.sh"
    exit 1
else
    echo -e "${RED}❌ All systems down${NC}"
    echo ""
    echo "Start services with:"
    echo "  ./scripts/start-backend.sh"
    echo "  ./scripts/start-frontend.sh"
    exit 2
fi
