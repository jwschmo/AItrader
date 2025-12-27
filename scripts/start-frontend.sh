#!/bin/bash
# HedgeFundFlow Frontend Startup Script

set -e

FRONTEND_DIR="/home/jwscho/swingTrader/frontend"
LOG_FILE="/tmp/frontend.log"

echo "================================================"
echo "HedgeFundFlow Frontend Startup"
echo "================================================"
echo ""

# Check if frontend directory exists
if [ ! -d "$FRONTEND_DIR" ]; then
    echo "❌ Frontend directory not found: $FRONTEND_DIR"
    exit 1
fi

# Check if node_modules exists
if [ ! -d "$FRONTEND_DIR/node_modules" ]; then
    echo "❌ node_modules not found. Running npm install..."
    cd "$FRONTEND_DIR"
    npm install
fi

# Check if auth service is running
echo "Checking backend services..."
if ! curl -s http://localhost:8008/health > /dev/null 2>&1; then
    echo "⚠️  Auth service (port 8008) is not responding"
    echo "   Start backend services first: ./scripts/start-backend.sh"
    read -p "Continue anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
else
    echo "✓ Auth service is running"
fi

echo ""
echo "Starting Next.js development server on port 3001..."
cd "$FRONTEND_DIR"

# Kill any existing Next.js processes
pkill -9 -f "next-server" 2>/dev/null || true
pkill -9 -f "next dev" 2>/dev/null || true

# Clean build cache
rm -rf .next/cache 2>/dev/null || true

# Start frontend
nohup npm run dev > "$LOG_FILE" 2>&1 &
FRONTEND_PID=$!

echo "  Frontend started (PID: $FRONTEND_PID)"
echo ""
echo "Waiting for Next.js to compile..."
sleep 8

# Check if it's running
if ps -p $FRONTEND_PID > /dev/null; then
    echo ""
    echo "================================================"
    echo "Frontend Startup Complete"
    echo "================================================"
    echo ""
    echo "Access the application at:"
    echo "  http://localhost:3001"
    echo ""
    echo "Pages available:"
    echo "  http://localhost:3001/login"
    echo "  http://localhost:3001/register"
    echo "  http://localhost:3001/dashboard"
    echo "  http://localhost:3001/settings"
    echo ""
    echo "View logs with:"
    echo "  tail -f $LOG_FILE"
    echo ""
    echo "Stop frontend with:"
    echo "  pkill -9 -f 'next-server'"
    echo "================================================"
else
    echo ""
    echo "❌ Frontend failed to start"
    echo "   Check logs: tail -100 $LOG_FILE"
    exit 1
fi
