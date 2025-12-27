# HedgeFundFlow Architecture

## Overview

HedgeFundFlow is a cloud-native, microservices-based options trading platform designed for institutional-grade volatility analysis and systematic trade generation.

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Frontend Layer                          │
│              Next.js 14 + React + Tailwind                  │
└─────────────────────────┬───────────────────────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────────┐
│                    API Gateway                              │
│                  (FastAPI + Kong)                           │
└─────────────────────────┬───────────────────────────────────┘
                          │
    ┌─────────────────────┼─────────────────────┐
    │                     │                     │
┌───▼───────┐  ┌──────────▼──────┐  ┌──────────▼─────────┐
│   Macro   │  │   RRG Service   │  │  Vol Surface       │
│  Engine   │  │                 │  │  Service           │
└───────────┘  └─────────────────┘  └────────────────────┘
    │                     │                     │
    └─────────────────────┼─────────────────────┘
                          │
    ┌─────────────────────┼─────────────────────┐
    │                     │                     │
┌───▼──────────┐  ┌───────▼──────┐  ┌──────────▼────────┐
│    Trade     │  │     Risk     │  │    Data           │
│ Constructor  │  │    Engine    │  │   Ingestion       │
└──────────────┘  └──────────────┘  └───────────────────┘
                          │
    ┌─────────────────────┼─────────────────────┐
    │                     │                     │
┌───▼──────────┐  ┌───────▼──────┐  ┌──────────▼────────┐
│ PostgreSQL   │  │ TimescaleDB  │  │   MinIO/S3        │
│   (OLTP)     │  │ (Time Series)│  │  (Artifacts)      │
└──────────────┘  └──────────────┘  └───────────────────┘
```

## Core Services

### 1. Macro Engine
**Purpose:** Volatility regime classification and VIX complex analysis

**Responsibilities:**
- Fetch and analyze VIX, VVIX, VIX9D, VIX3M
- Calculate volatility risk premium (VRP)
- Classify market regime (Complacent, Normal, Elevated, Crisis)
- Monitor term structure (contango/backwardation)

**Technology:**
- FastAPI
- TimescaleDB for time-series data
- Redis for caching
- pandas/numpy for calculations

**Endpoints:**
- `GET /api/v1/macro/regime` - Current volatility regime
- `GET /api/v1/macro/vix` - VIX complex data
- `GET /api/v1/macro/history` - Historical regime data

### 2. RRG Service
**Purpose:** Sector rotation analysis using Relative Rotation Graphs

**Responsibilities:**
- Calculate relative strength (13-week) for 11 SPDR sectors
- Calculate momentum (4-week delta)
- Classify sectors into quadrants (Leading, Improving, Lagging, Weakening)
- Generate sector weight recommendations

**Technology:**
- FastAPI
- TimescaleDB
- yfinance/Polygon.io for price data

**Endpoints:**
- `GET /api/v1/rrg/current` - Current RRG snapshot
- `GET /api/v1/rrg/sectors` - Sector-specific data
- `GET /api/v1/rrg/history` - Historical trajectories

### 3. Volatility Surface Service
**Purpose:** Options IV analysis and surface modeling

**Responsibilities:**
- Fetch options chains from Polygon.io/Tradier
- Calculate IV Rank (52-week percentile)
- Compute put-call skew
- Detect volatility anomalies using ML
- Build volatility surfaces

**Technology:**
- FastAPI
- Polygon.io/Tradier APIs
- py_vollib for IV calculations
- scikit-learn for anomaly detection

**Endpoints:**
- `GET /api/v1/volsurface/iv-rank/{ticker}` - IV Rank data
- `GET /api/v1/volsurface/skew/{ticker}` - Skew metrics
- `GET /api/v1/volsurface/surface/{ticker}` - Full surface

### 4. Trade Constructor
**Purpose:** Automated options strategy generation

**Responsibilities:**
- Combine signals from Macro, RRG, and Vol Surface
- Generate trade candidates (Iron Condors, Spreads, Calendars)
- Calculate expected value and POP
- Apply position sizing rules

**Technology:**
- FastAPI
- PostgreSQL for trade storage
- QuantLib for options pricing

**Endpoints:**
- `POST /api/v1/trades/suggest` - Generate trade ideas
- `GET /api/v1/trades/strategies` - List available strategies
- `POST /api/v1/trades/validate` - Validate trade legs

### 5. Risk Engine
**Purpose:** Portfolio risk management and compliance

**Responsibilities:**
- Calculate portfolio VaR (95%, 99%)
- Monitor position concentrations
- Enforce position/sector limits
- Generate compliance reports
- Real-time risk dashboards

**Technology:**
- FastAPI
- PostgreSQL
- scipy for risk calculations

**Endpoints:**
- `GET /api/v1/risk/var` - Portfolio VaR
- `GET /api/v1/risk/exposure` - Exposure breakdown
- `GET /api/v1/risk/compliance` - Compliance status

### 6. Data Ingestion Service
**Purpose:** Market data collection and ETL pipeline

**Responsibilities:**
- Scheduled data fetching (EOD, intraday)
- Options chain collection
- Data quality checks
- Historical backfill

**Technology:**
- FastAPI
- Celery for scheduled tasks
- TimescaleDB for storage

**Endpoints:**
- `POST /api/v1/ingest/trigger` - Manual ingestion
- `GET /api/v1/ingest/status` - Ingestion status

### 7. Auth Service
**Purpose:** Authentication and authorization

**Responsibilities:**
- User authentication (JWT)
- Role-based access control (RBAC)
- MFA support
- API key management

**Technology:**
- FastAPI
- PostgreSQL
- python-jose for JWT

**Endpoints:**
- `POST /api/v1/auth/login` - User login
- `POST /api/v1/auth/register` - User registration
- `POST /api/v1/auth/refresh` - Token refresh

## Data Layer

### PostgreSQL (OLTP)
- User accounts
- Trade records
- Portfolio positions
- Audit logs

### TimescaleDB (Time Series)
- Market price data
- Options chains
- VIX complex history
- Calculated metrics

### MinIO/S3 (Object Storage)
- Backtest results
- Reports (PDF/Markdown)
- ML model artifacts
- Large datasets

### Redis
- Session management
- Rate limiting
- Real-time caching
- Celery broker

## Infrastructure

### Kubernetes (GKE/EKS)
- Container orchestration
- Auto-scaling
- Service discovery
- Health monitoring

### Terraform
- Infrastructure as Code
- Multi-environment management
- Cloud resource provisioning

### Monitoring Stack
- Prometheus - Metrics collection
- Grafana - Visualization
- Loki - Log aggregation
- Jaeger - Distributed tracing

## Security

### Authentication & Authorization
- JWT tokens with refresh mechanism
- OAuth2 integration (Google, GitHub)
- RBAC with roles: Trader, Quant, Compliance, Admin

### Data Protection
- TLS/SSL for all communications
- Encrypted secrets (KMS)
- Database encryption at rest
- Regular security audits

### Compliance
- SOC 2 Type II alignment
- SEC 17a-4 audit trails
- GDPR data handling
- Regular penetration testing

## Scalability

### Horizontal Scaling
- Stateless microservices
- Load balancing via K8s
- Auto-scaling based on metrics

### Performance Optimization
- Redis caching layer
- Database query optimization
- Async processing with Celery
- CDN for frontend assets

## Disaster Recovery

### Backup Strategy
- Automated daily database backups
- Point-in-time recovery (PITR)
- Multi-region replication
- S3 versioning for artifacts

### High Availability
- Multi-AZ deployment
- Database failover
- 99.95% uptime SLA
- RTO: 30 minutes, RPO: 5 minutes

## Development Workflow

1. **Local Development**
   - Docker Compose for local services
   - Hot-reload for frontend/backend
   - Local database seeding

2. **CI/CD Pipeline**
   - GitHub Actions
   - Automated testing
   - Security scanning
   - Automated deployments

3. **Environments**
   - Development (local)
   - Staging (GKE/EKS)
   - Production (GKE/EKS)

## Future Enhancements

- Machine learning regime prediction
- Reinforcement learning for strategy optimization
- Real-time WebSocket data feeds
- Mobile app (React Native)
- Advanced backtesting framework
