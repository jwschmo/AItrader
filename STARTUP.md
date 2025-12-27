# HedgeFundFlow - Startup Guide

Complete guide to starting all services for the HedgeFundFlow platform.

## System Architecture

- **Frontend**: Next.js 14 (Port 3001)
- **Backend**: 8 FastAPI microservices (Ports 8001-8008)
- **Databases**: PostgreSQL (5432) + TimescaleDB (5432)

## Prerequisites

### 1. Database Setup

Ensure PostgreSQL is running and configured:

```bash
# Check PostgreSQL status
sudo systemctl status postgresql

# If not running, start it
sudo systemctl start postgresql

# Verify databases exist
sudo -u postgres psql -l | grep -E "hedgefundflow|timescale"
```

If databases don't exist:

```bash
# Create databases
sudo -u postgres psql -c "CREATE DATABASE hedgefundflow;"
sudo -u postgres psql -c "CREATE DATABASE timescale;"

# Set password (should be 'changeme' as per .env)
sudo -u postgres psql -c "ALTER USER postgres PASSWORD 'changeme';"
```

### 2. Python Environment

```bash
# Verify virtual environment exists
ls /home/jwscho/swingTrader/backend/venv/bin/python

# If not, create it
cd /home/jwscho/swingTrader/backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Node Modules

```bash
# Ensure frontend dependencies are installed
cd /home/jwscho/swingTrader/frontend
npm install
```

## Quick Start

### Option 1: Use Startup Scripts (Recommended)

```bash
# Start all backend services
cd /home/jwscho/swingTrader
./scripts/start-backend.sh

# In a new terminal, start frontend
./scripts/start-frontend.sh

# To stop everything
./scripts/stop-all.sh
```

### Option 2: Manual Startup

See sections below for detailed manual startup instructions.

## Manual Startup Instructions

### Backend Services (8 Microservices)

Start each service in the background with logging:

```bash
cd /home/jwscho/swingTrader/backend

# 1. Macro Engine (Port 8001)
cd services/macro-engine
nohup ../../venv/bin/uvicorn main:app --host 0.0.0.0 --port 8001 > /tmp/macro-engine.log 2>&1 &
cd ../..

# 2. Vol Surface (Port 8006)
cd services/volsurface
nohup ../../venv/bin/uvicorn main:app --host 0.0.0.0 --port 8006 > /tmp/volsurface.log 2>&1 &
cd ../..

# 3. Data Ingestion (Port 8003)
cd services/data-ingestion
nohup ../../venv/bin/uvicorn main:app --host 0.0.0.0 --port 8003 > /tmp/data-ingestion.log 2>&1 &
cd ../..

# 4. Trade Constructor (Port 8004)
cd services/trade-constructor
nohup ../../venv/bin/uvicorn main:app --host 0.0.0.0 --port 8004 > /tmp/trade-constructor.log 2>&1 &
cd ../..

# 5. Risk Engine (Port 8005)
cd services/risk-engine
nohup ../../venv/bin/uvicorn main:app --host 0.0.0.0 --port 8005 > /tmp/risk-engine.log 2>&1 &
cd ../..

# 6. Portfolio Service (Port 8002)
cd services/portfolio
nohup ../../venv/bin/uvicorn main:app --host 0.0.0.0 --port 8002 > /tmp/portfolio.log 2>&1 &
cd ../..

# 7. Backtesting (Port 8007)
cd services/backtesting
nohup ../../venv/bin/uvicorn main:app --host 0.0.0.0 --port 8007 > /tmp/backtesting.log 2>&1 &
cd ../..

# 8. Auth Service (Port 8008) - MUST START LAST
cd services/auth-service
nohup ../../venv/bin/uvicorn main:app --host 0.0.0.0 --port 8008 > /tmp/auth-service.log 2>&1 &
cd ../..
```

### Frontend (Next.js)

```bash
cd /home/jwscho/swingTrader/frontend

# Start development server on port 3001
npm run dev > /tmp/frontend.log 2>&1 &
```

## Health Checks

### Check All Services Are Running

```bash
# Check ports are listening
netstat -tln | grep -E ":(3001|8001|8002|8003|8004|8005|8006|8007|8008)"

# Expected output: 9 ports (1 frontend + 8 backend)
```

### Check Individual Service Health

```bash
# Backend services all have /health endpoint
curl http://localhost:8001/health | python3 -m json.tool  # Macro Engine
curl http://localhost:8002/health | python3 -m json.tool  # Portfolio
curl http://localhost:8003/health | python3 -m json.tool  # Data Ingestion
curl http://localhost:8004/health | python3 -m json.tool  # Trade Constructor
curl http://localhost:8005/health | python3 -m json.tool  # Risk Engine
curl http://localhost:8006/health | python3 -m json.tool  # Vol Surface
curl http://localhost:8007/health | python3 -m json.tool  # Backtesting
curl http://localhost:8008/health | python3 -m json.tool  # Auth Service

# Frontend (should return HTML)
curl http://localhost:3001 | head -20
```

### Check Service Logs

All services log to `/tmp/`:

```bash
# Backend service logs
tail -f /tmp/macro-engine.log
tail -f /tmp/portfolio.log
tail -f /tmp/data-ingestion.log
tail -f /tmp/trade-constructor.log
tail -f /tmp/risk-engine.log
tail -f /tmp/volsurface.log
tail -f /tmp/backtesting.log
tail -f /tmp/auth-service.log

# Frontend log
tail -f /tmp/frontend.log
```

## Access Points

Once all services are running:

- **Frontend**: http://localhost:3001
- **Login Page**: http://localhost:3001/login
- **Register Page**: http://localhost:3001/register
- **Settings Page**: http://localhost:3001/settings
- **Dashboard**: http://localhost:3001/dashboard

### API Documentation

Each backend service provides OpenAPI docs:

- http://localhost:8001/docs (Macro Engine)
- http://localhost:8002/docs (Portfolio)
- http://localhost:8003/docs (Data Ingestion)
- http://localhost:8004/docs (Trade Constructor)
- http://localhost:8005/docs (Risk Engine)
- http://localhost:8006/docs (Vol Surface)
- http://localhost:8007/docs (Backtesting)
- http://localhost:8008/docs (Auth Service)

## Shutdown

### Quick Shutdown

```bash
# Use the shutdown script
./scripts/stop-all.sh
```

### Manual Shutdown

```bash
# Kill all backend services
pkill -9 -f "uvicorn main:app"

# Kill frontend
pkill -9 -f "next-server"
pkill -9 -f "next dev"

# Verify all ports are clear
netstat -tln | grep -E ":(3001|8001|8002|8003|8004|8005|8006|8007|8008)" || echo "All clear"
```

## Troubleshooting

### Port Already in Use

```bash
# Find and kill process on specific port (example: 8008)
lsof -ti:8008 | xargs -r kill -9

# Check what's using a port
lsof -i:8008
```

### Database Connection Errors

```bash
# Check PostgreSQL is running
sudo systemctl status postgresql

# Check password is correct in .env
cat /home/jwscho/swingTrader/backend/.env | grep POSTGRES_URL

# Test connection manually
psql postgresql://postgres:changeme@localhost:5432/hedgefundflow -c "SELECT version();"
```

### Frontend Build Errors

```bash
cd /home/jwscho/swingTrader/frontend

# Clean build cache
rm -rf .next node_modules/.cache

# Reinstall dependencies
npm install

# Restart dev server
npm run dev
```

### TimescaleDB Initialization Issues

```bash
# Reinitialize TimescaleDB hypertables
cd /home/jwscho/swingTrader/backend
./venv/bin/python -c "from shared.utils.database import init_timescale_hypertables; import asyncio; asyncio.run(init_timescale_hypertables())"
```

### Authentication Database Not Initialized

```bash
# Initialize auth tables
cd /home/jwscho/swingTrader/backend
./venv/bin/python init_auth_db.py
```

## Environment Configuration

### Backend (.env)

Location: `/home/jwscho/swingTrader/backend/.env`

```bash
POSTGRES_URL=postgresql+asyncpg://postgres:changeme@localhost:5432/hedgefundflow
TIMESCALE_URL=postgresql+asyncpg://postgres:changeme@localhost:5432/timescale
JWT_SECRET_KEY=dev-secret-key-change-in-production-use-strong-random-value
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30
AUTH_SERVICE_PORT=8008
```

### Frontend (.env.local)

Location: `/home/jwscho/swingTrader/frontend/.env.local`

```bash
NEXT_PUBLIC_API_URL=http://localhost:8008
NEXT_PUBLIC_WS_URL=ws://localhost:8000
PORT=3001
```

## Service Dependencies

Start order matters for some services:

1. **Database** must be running first
2. **Data Ingestion** should start before services that consume market data
3. **Auth Service** should be available before frontend
4. **Frontend** should start last (depends on Auth Service)

## Development Workflow

### Full Stack Development

```bash
# Terminal 1: Backend services
./scripts/start-backend.sh
tail -f /tmp/*.log

# Terminal 2: Frontend with hot reload
cd frontend
npm run dev

# Terminal 3: Monitor health
watch -n 5 'curl -s http://localhost:8008/health | python3 -m json.tool'
```

### Backend Only Development

```bash
# Start just the services you need
cd /home/jwscho/swingTrader/backend/services/auth-service
../../venv/bin/uvicorn main:app --reload --port 8008
```

### Frontend Only Development

```bash
# Use mock API or point to remote backend
cd /home/jwscho/swingTrader/frontend
NEXT_PUBLIC_API_URL=http://remote-backend:8008 npm run dev
```

## Production Deployment Notes

For production deployment:

1. Change `JWT_SECRET_KEY` to a strong random value
2. Update database passwords
3. Use process manager (systemd, PM2, or Docker)
4. Configure reverse proxy (nginx/Caddy)
5. Enable HTTPS/TLS
6. Set up monitoring and log aggregation
7. Configure CORS properly for your domain
8. Use `npm run build && npm start` for frontend
9. Set `NODE_ENV=production`
10. Configure rate limiting and API keys

---

**Last Updated**: 2025-11-13
**Platform Version**: 0.1.0
