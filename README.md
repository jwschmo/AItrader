# HedgeFundFlow

**Cloud-Based Institutional-Grade Options Trading Platform**

![Version](https://img.shields.io/badge/version-0.1.0-blue)
![License](https://img.shields.io/badge/license-Proprietary-red)

## Overview

HedgeFundFlow is a cloud-native trading platform that systematizes weekly discretionary trading workflows used by professional volatility traders. The platform automates data ingestion, signal generation, sector rotation analysis, volatility surface visualization, and trade construction.

### Key Features

- **Macro & Volatility Regime Engine** - Real-time VIX complex analysis and regime classification
- **Sector Rotation (RRG) Module** - 11 SPDR sectors relative strength analysis
- **Volatility Surface Analyzer** - IV Rank, skew detection, and ML-based anomaly detection
- **Trade Constructor** - Automated options strategy generation (Iron Condors, Spreads, Calendars)
- **Portfolio Risk & Compliance** - Real-time VaR monitoring and regulatory compliance
- **Backtesting Engine** - Historical simulation with event-driven fills

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Frontend (Next.js)                      │
│                   React + Tailwind + Plotly                 │
└─────────────────────────┬───────────────────────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────────┐
│                    API Gateway                              │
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

## Tech Stack

| Layer | Technology |
|-------|------------|
| **Frontend** | React, Next.js 14, Tailwind CSS, Plotly.js |
| **Backend** | Python 3.11+, FastAPI, Celery, Redis |
| **Data Layer** | PostgreSQL 15, TimescaleDB, MinIO |
| **ML/Analytics** | PyTorch, scikit-learn, pandas, numpy |
| **Infrastructure** | Kubernetes (GKE/EKS), Terraform, Docker |
| **CI/CD** | GitHub Actions, Cloud Build |
| **Observability** | Prometheus, Grafana, Loki |
| **Security** | OAuth2, RBAC, KMS encryption |

## Quick Start

### Prerequisites

- Docker Desktop 24+ / Docker Engine 24+
- Python 3.11+
- Node.js 20+
- kubectl (for K8s deployment)
- Terraform 1.6+ (for infrastructure)

### Local Development Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd swingTrader
   ```

2. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your API keys and configuration
   ```

3. **Start services with Docker Compose**
   ```bash
   make dev-up
   ```

4. **Access the application**
   - Frontend: http://localhost:3000
   - API Gateway: http://localhost:8000
   - API Docs: http://localhost:8000/docs

### Development Commands

```bash
# Start all services
make dev-up

# Stop all services
make dev-down

# View logs
make logs

# Run tests
make test

# Run backend tests only
make test-backend

# Run frontend tests only
make test-frontend

# Format code
make format

# Lint code
make lint

# Build production images
make build

# Deploy to staging
make deploy-staging

# Deploy to production
make deploy-prod
```

## Project Structure

```
.
├── backend/
│   ├── services/
│   │   ├── macro-engine/        # VIX regime analysis
│   │   ├── rrg-service/         # Sector rotation
│   │   ├── volsurface-service/  # IV analysis
│   │   ├── trade-constructor/   # Strategy generation
│   │   ├── risk-engine/         # Portfolio risk
│   │   ├── data-ingestion/      # Market data pipeline
│   │   └── auth-service/        # Authentication
│   └── shared/
│       ├── models/              # Shared data models
│       ├── utils/               # Common utilities
│       └── config/              # Configuration
├── frontend/
│   └── src/
│       ├── app/                 # Next.js 14 app router
│       ├── components/          # React components
│       ├── lib/                 # Frontend utilities
│       └── hooks/               # Custom React hooks
├── infrastructure/
│   ├── terraform/               # Infrastructure as Code
│   ├── kubernetes/              # K8s manifests
│   └── docker/                  # Dockerfiles
├── scripts/                     # Automation scripts
├── tests/                       # Test suites
└── docs/                        # Documentation
```

## API Documentation

API documentation is available at `/docs` when running the services. Key endpoints:

- `GET /api/v1/macro` - Volatility regime data
- `GET /api/v1/rrg` - Sector rotation analysis
- `GET /api/v1/volsurface` - IV metrics
- `POST /api/v1/trades/suggest` - Generate trade ideas
- `POST /api/v1/orders` - Place orders

See [API Documentation](docs/api/README.md) for detailed specifications.

## Development Workflow

1. Create a feature branch: `git checkout -b feature/your-feature`
2. Make changes and write tests
3. Run tests: `make test`
4. Commit with conventional commits: `git commit -m "feat: add new feature"`
5. Push and create a pull request

## Deployment

### Staging Deployment
```bash
make deploy-staging
```

### Production Deployment
```bash
make deploy-prod
```

See [Deployment Guide](docs/deployment.md) for detailed instructions.

## Security & Compliance

- **SOC 2 Type II** compliance alignment
- **SEC 17a-4** WORM storage for audit trails
- Multi-factor authentication (MFA)
- Role-based access control (RBAC)
- End-to-end encryption for sensitive data

## Roadmap

- **Phase 1 (Q1-Q2 2026)**: MVP - Macro Engine, RRG, Vol Surface Dashboard
- **Phase 2 (Q3 2026)**: Execution - Broker API integration, risk compliance
- **Phase 3 (Q4 2026)**: Backtesting - Simulation engine, reporting
- **Phase 4 (Q1 2027)**: Enterprise - Multi-account support, workflows
- **Phase 5 (2027+)**: AI Insights - RL strategy optimizer

## License

Proprietary - All Rights Reserved

## Support

For issues, questions, or support:
- Email: support@hedgefundflow.com
- Documentation: [docs.hedgefundflow.com](https://docs.hedgefundflow.com)

---

**Built with ❤️ by the HedgeFundFlow Team**
