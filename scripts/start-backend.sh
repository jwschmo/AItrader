#!/bin/bash
# HedgeFundFlow Backend Startup Script
# Starts all 8 microservices

set -e

BACKEND_DIR="/home/jwscho/swingTrader/backend"
VENV_PYTHON="$BACKEND_DIR/venv/bin/python"
VENV_UVICORN="$BACKEND_DIR/venv/bin/uvicorn"

echo "================================================"
echo "HedgeFundFlow Backend Startup"
echo "================================================"
echo ""

# Check if virtual environment exists
if [ ! -f "$VENV_PYTHON" ]; then
    echo "❌ Virtual environment not found at $BACKEND_DIR/venv"
    echo "   Please run: cd $BACKEND_DIR && python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt"
    exit 1
fi

# Check if PostgreSQL is running
if ! pg_isready -q; then
    echo "❌ PostgreSQL is not running"
    echo "   Please start PostgreSQL: sudo systemctl start postgresql"
    exit 1
fi

echo "✓ Virtual environment found"
echo "✓ PostgreSQL is running"
echo ""

# Function to start a service
start_service() {
    local service_name=$1
    local service_port=$2
    local service_dir="$BACKEND_DIR/services/$service_name"
    local log_file="/tmp/${service_name}.log"

    if [ ! -d "$service_dir" ]; then
        echo "⚠️  Service directory not found: $service_dir"
        return 1
    fi

    echo "Starting $service_name on port $service_port..."
    cd "$service_dir"
    nohup $VENV_UVICORN main:app --host 0.0.0.0 --port $service_port > "$log_file" 2>&1 &
    local pid=$!
    sleep 2

    # Check if process is still running
    if ps -p $pid > /dev/null; then
        echo "  ✓ $service_name started (PID: $pid, Log: $log_file)"
    else
        echo "  ❌ $service_name failed to start (check $log_file)"
        return 1
    fi
}

echo "Starting backend services..."
echo ""

# Start services in optimal order
start_service "macro-engine" 8001
start_service "portfolio" 8002
start_service "data-ingestion" 8003
start_service "trade-constructor" 8004
start_service "risk-engine" 8005
start_service "volsurface" 8006
start_service "backtesting" 8007
start_service "auth-service" 8008

echo ""
echo "================================================"
echo "Waiting for services to initialize..."
sleep 5
echo ""

# Health check
echo "Running health checks..."
echo ""

healthy=0
total=8

for port in 8001 8002 8003 8004 8005 8006 8007 8008; do
    if curl -s http://localhost:$port/health > /dev/null 2>&1; then
        echo "  ✓ Port $port is healthy"
        ((healthy++))
    else
        echo "  ⚠️  Port $port is not responding"
    fi
done

echo ""
echo "================================================"
echo "Backend Startup Complete"
echo "================================================"
echo "Status: $healthy/$total services healthy"
echo ""
echo "View logs with:"
echo "  tail -f /tmp/*.log"
echo ""
echo "Stop all services with:"
echo "  ./scripts/stop-all.sh"
echo "================================================"
