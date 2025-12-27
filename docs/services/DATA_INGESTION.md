# Data Ingestion Service

## Overview

The Data Ingestion Service is responsible for fetching and storing market data from various sources (yfinance, Polygon.io, Tradier) into TimescaleDB. It handles:

- Daily OHLCV price data for stocks and ETFs
- VIX complex data (VIX, VVIX, VIX9D, VIX3M, VIX6M)
- SPY realized volatility calculations
- Scheduled and on-demand data fetching

## API Endpoints

### POST /api/v1/ingest/prices
Manually trigger price data ingestion for specified tickers.

**Request Body:**
```json
{
  "tickers": ["SPY", "QQQ", "XLK"],
  "start_date": "2024-01-01T00:00:00",  // optional
  "end_date": "2024-12-31T00:00:00"      // optional
}
```

**Response:**
```json
{
  "job_id": "uuid",
  "status": "completed",
  "records_fetched": 250,
  "records_inserted": 250,
  "duration_seconds": 5.2,
  "message": "Successfully ingested data for 3 tickers"
}
```

### POST /api/v1/ingest/vix
Fetch and store latest VIX complex data.

**Response:**
```json
{
  "timestamp": "2025-11-12T14:30:00Z",
  "vix": 16.5,
  "vvix": 82.3,
  "vix9d": 15.8,
  "vix3m": 17.2,
  "vix6m": 18.1,
  "spy_close": 450.25,
  "spy_realized_vol": 13.2,
  "term_structure": "Contango",
  "vrp": 3.3,
  "vix_vvix_ratio": 0.20
}
```

### GET /api/v1/vix/latest
Get the most recent VIX complex data from database.

### GET /api/v1/prices/{ticker}
Get price history for a ticker.

**Query Parameters:**
- `start_date`: Start date (optional)
- `end_date`: End date (optional)
- `limit`: Maximum records to return (1-1000, default: 100)

**Example:**
```bash
curl "http://localhost:8006/api/v1/prices/SPY?limit=50"
```

## Celery Tasks

### Scheduled Tasks

#### fetch_vix_complex_task
- **Schedule**: Every 15 minutes during market hours (9:00-16:00 ET, Mon-Fri)
- **Purpose**: Fetch latest VIX complex data
- **Data Source**: yfinance (free)

#### fetch_daily_prices_task
- **Schedule**: Daily at 5:30 PM ET (after market close)
- **Purpose**: Fetch EOD prices for all default tickers
- **Tickers**: SPY, QQQ, IWM, + 11 SPDR sector ETFs

#### backfill_historical_data_task
- **Schedule**: Weekly on Sunday at 2:00 AM
- **Purpose**: Backfill last 30 days of data
- **Ensures**: No gaps in historical data

### Manual Task Invocation

```python
from services.data_ingestion.tasks import fetch_vix_complex_task

# Trigger VIX ingestion
result = await fetch_vix_complex_task()
```

## Data Sources

### YFinance (Default - Free)
- Daily OHLCV data
- VIX complex (^VIX, ^VVIX, ^VIX9D, ^VIX3M)
- Real-time quotes
- **Pros**: Free, reliable, easy to use
- **Cons**: Rate limits, delayed data

### Polygon.io (Premium)
- Real-time and historical data
- Options chains
- Better data quality
- **Requires**: API key (`POLYGON_API_KEY` in .env)

### Tradier (Alternative)
- Broker-grade data
- Options chains
- **Requires**: API key (`TRADIER_API_KEY` in .env)

## Database Schema

### price_data (TimescaleDB Hypertable)
```sql
CREATE TABLE price_data (
    id SERIAL PRIMARY KEY,
    ticker VARCHAR(20) NOT NULL,
    timestamp TIMESTAMP NOT NULL,
    open FLOAT NOT NULL,
    high FLOAT NOT NULL,
    low FLOAT NOT NULL,
    close FLOAT NOT NULL,
    volume FLOAT NOT NULL,
    adjusted_close FLOAT,
    source VARCHAR(50) NOT NULL,
    created_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(ticker, timestamp, source)
);

SELECT create_hypertable('price_data', 'timestamp', chunk_time_interval => INTERVAL '1 week');
```

### vix_complex_data (TimescaleDB Hypertable)
```sql
CREATE TABLE vix_complex_data (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMP NOT NULL UNIQUE,
    vix FLOAT,
    vvix FLOAT,
    vix9d FLOAT,
    vix3m FLOAT,
    vix6m FLOAT,
    spy_close FLOAT,
    spy_realized_vol FLOAT,
    term_structure VARCHAR(20),
    vrp FLOAT,
    vix_vvix_ratio FLOAT,
    source VARCHAR(50) NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);

SELECT create_hypertable('vix_complex_data', 'timestamp', chunk_time_interval => INTERVAL '1 month');
```

## Testing

```bash
# Start only the data ingestion service
docker-compose up -d data-ingestion timescaledb

# Test VIX ingestion
curl -X POST http://localhost:8006/api/v1/ingest/vix

# Test price ingestion
curl -X POST http://localhost:8006/api/v1/ingest/prices \
  -H "Content-Type: application/json" \
  -d '{"tickers": ["SPY", "QQQ"]}'

# Get latest VIX
curl http://localhost:8006/api/v1/vix/latest

# Get SPY price history
curl "http://localhost:8006/api/v1/prices/SPY?limit=10"
```

## Monitoring

- **Health Check**: `GET /health`
- **Job Status**: `GET /api/v1/status/jobs`
- **Logs**: Check `data_ingestion_log` table
- **Metrics**: Prometheus metrics at `/metrics`

## Configuration

Key environment variables:

```bash
# Data sources
POLYGON_API_KEY=your_key_here
TRADIER_API_KEY=your_key_here
YF_ENABLED=true

# Database
TIMESCALE_HOST=localhost
TIMESCALE_PORT=5433
TIMESCALE_DB=marketdata

# Celery
CELERY_BROKER_URL=redis://localhost:6379/1
CELERY_RESULT_BACKEND=redis://localhost:6379/2
```

## Troubleshooting

### No data being ingested
1. Check database connection: `GET /health`
2. Verify API keys are set
3. Check Celery worker status: `celery -A shared.celery_app inspect active`

### Data gaps
- Run manual backfill: `POST /api/v1/ingest/prices` with date range
- Check `data_ingestion_log` table for errors

### Slow ingestion
- Reduce number of tickers
- Use Polygon.io instead of yfinance
- Increase worker concurrency
