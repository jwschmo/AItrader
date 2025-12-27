#!/bin/bash
# HedgeFundFlow Shutdown Script
# Stops all services (frontend + backend)

echo "================================================"
echo "HedgeFundFlow Shutdown"
echo "================================================"
echo ""

# Function to check if any processes are using a port
check_port() {
    local port=$1
    lsof -ti:$port 2>/dev/null
}

# Stop Next.js frontend
echo "Stopping frontend services..."
pkill -9 -f "next-server" 2>/dev/null && echo "  ✓ next-server stopped" || echo "  - next-server not running"
pkill -9 -f "next dev" 2>/dev/null && echo "  ✓ next dev stopped" || echo "  - next dev not running"

# Stop all backend services
echo ""
echo "Stopping backend services..."
pkill -9 -f "uvicorn main:app" 2>/dev/null && echo "  ✓ All uvicorn processes stopped" || echo "  - No uvicorn processes running"

# Give processes time to terminate
sleep 2

# Force kill any remaining processes on our ports
echo ""
echo "Cleaning up ports..."
for port in 3001 8001 8002 8003 8004 8005 8006 8007 8008; do
    if pid=$(check_port $port); then
        echo "  Killing remaining process on port $port (PID: $pid)"
        kill -9 $pid 2>/dev/null || true
    fi
done

# Verify all ports are clear
sleep 1
echo ""
echo "Verifying shutdown..."

ports_in_use=0
for port in 3001 8001 8002 8003 8004 8005 8006 8007 8008; do
    if check_port $port > /dev/null; then
        echo "  ⚠️  Port $port still in use"
        ((ports_in_use++))
    fi
done

echo ""
if [ $ports_in_use -eq 0 ]; then
    echo "================================================"
    echo "✓ All services stopped successfully"
    echo "================================================"
    echo ""
    echo "Logs are preserved in /tmp/"
    echo "  Backend: /tmp/*-engine.log, /tmp/*-service.log"
    echo "  Frontend: /tmp/frontend.log"
    echo ""
    echo "To restart:"
    echo "  ./scripts/start-backend.sh"
    echo "  ./scripts/start-frontend.sh"
    echo "================================================"
else
    echo "================================================"
    echo "⚠️  $ports_in_use port(s) still in use"
    echo "================================================"
    echo ""
    echo "Manual cleanup may be required:"
    echo "  lsof -ti:PORT | xargs kill -9"
    exit 1
fi
