# HedgeFundFlow - Quick Start

One-page quick reference for starting the platform.

## TL;DR

```bash
cd /home/jwscho/swingTrader

# Start everything
./scripts/start-backend.sh
./scripts/start-frontend.sh

# Check health
./scripts/health-check.sh

# Stop everything
./scripts/stop-all.sh
```

## Access Points

- **Frontend**: http://localhost:3001
- **Login**: http://localhost:3001/login
- **Dashboard**: http://localhost:3001/dashboard

## Service Ports

| Service | Port | URL |
|---------|------|-----|
| Frontend | 3001 | http://localhost:3001 |
| Macro Engine | 8001 | http://localhost:8001/docs |
| Portfolio | 8002 | http://localhost:8002/docs |
| Data Ingestion | 8003 | http://localhost:8003/docs |
| Trade Constructor | 8004 | http://localhost:8004/docs |
| Risk Engine | 8005 | http://localhost:8005/docs |
| Vol Surface | 8006 | http://localhost:8006/docs |
| Backtesting | 8007 | http://localhost:8007/docs |
| Auth Service | 8008 | http://localhost:8008/docs |

## Scripts

All scripts are in `/home/jwscho/swingTrader/scripts/`:

- `start-backend.sh` - Start all 8 backend services
- `start-frontend.sh` - Start Next.js frontend on port 3001
- `stop-all.sh` - Stop all services (frontend + backend)
- `health-check.sh` - Check health of all services

## Logs

All services log to `/tmp/`:

```bash
# View all logs
tail -f /tmp/*.log

# View specific service
tail -f /tmp/auth-service.log
tail -f /tmp/frontend.log
```

## Common Commands

```bash
# Check what's running
netstat -tln | grep -E ":(3001|800[1-8])"

# Kill specific service
lsof -ti:8008 | xargs kill -9

# Restart just auth service
cd backend/services/auth-service
../../venv/bin/uvicorn main:app --reload --port 8008

# Clean frontend cache
cd frontend
rm -rf .next node_modules/.cache
npm run dev
```

## First Time Setup

```bash
# 1. Ensure PostgreSQL is running
sudo systemctl start postgresql

# 2. Set database password
sudo -u postgres psql -c "ALTER USER postgres PASSWORD 'changeme';"

# 3. Create databases
sudo -u postgres psql -c "CREATE DATABASE hedgefundflow;"
sudo -u postgres psql -c "CREATE DATABASE timescale;"

# 4. Initialize auth tables
cd backend
./venv/bin/python init_auth_db.py

# 5. Start services
cd ..
./scripts/start-backend.sh
./scripts/start-frontend.sh
```

## Environment Files

**Backend**: `/home/jwscho/swingTrader/backend/.env`
```bash
POSTGRES_URL=postgresql+asyncpg://postgres:changeme@localhost:5432/hedgefundflow
TIMESCALE_URL=postgresql+asyncpg://postgres:changeme@localhost:5432/timescale
JWT_SECRET_KEY=dev-secret-key-change-in-production-use-strong-random-value
```

**Frontend**: `/home/jwscho/swingTrader/frontend/.env.local`
```bash
NEXT_PUBLIC_API_URL=http://localhost:8008
PORT=3001
```

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Port in use | `lsof -ti:PORT \| xargs kill -9` |
| Database connection failed | Check PostgreSQL: `sudo systemctl status postgresql` |
| Frontend build errors | `cd frontend && rm -rf .next && npm run dev` |
| Auth service not responding | Check logs: `tail -100 /tmp/auth-service.log` |

## Full Documentation

See `STARTUP.md` for complete documentation.
