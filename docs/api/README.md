# HedgeFundFlow API Documentation

## Base URLs

| Environment | URL |
|-------------|-----|
| Development | `http://localhost:8000` |
| Staging | `https://api-staging.hedgefundflow.com` |
| Production | `https://api.hedgefundflow.com` |

## Authentication

All API requests require authentication via JWT tokens.

### Obtaining a Token

```bash
POST /api/v1/auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "your-password"
}
```

Response:
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "token_type": "bearer",
  "expires_in": 1800
}
```

### Using the Token

Include the token in the Authorization header:

```bash
Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc...
```

## Core Endpoints

### Macro Engine

#### Get Current Volatility Regime
```bash
GET /api/v1/macro/regime
```

Response:
```json
{
  "regime": "Normal",
  "vix": 16.5,
  "vvix": 82.3,
  "vix9d": 15.8,
  "vix3m": 17.2,
  "term_structure": "Contango",
  "vrp": 3.2,
  "timestamp": "2025-11-12T14:30:00Z"
}
```

### RRG Service

#### Get Current Sector Rotation
```bash
GET /api/v1/rrg/current
```

Response:
```json
{
  "sectors": [
    {
      "ticker": "XLK",
      "name": "Technology",
      "relative_strength": 105.2,
      "momentum": 2.3,
      "quadrant": "Leading"
    }
  ],
  "timestamp": "2025-11-12T14:30:00Z"
}
```

### Volatility Surface

#### Get IV Rank
```bash
GET /api/v1/volsurface/iv-rank/{ticker}
```

Response:
```json
{
  "ticker": "SPY",
  "current_iv": 15.5,
  "iv_rank": 45,
  "iv_52week_high": 35.2,
  "iv_52week_low": 10.1,
  "realized_vol": 12.3,
  "iv_diff": 3.2
}
```

### Trade Constructor

#### Generate Trade Suggestions
```bash
POST /api/v1/trades/suggest
Content-Type: application/json

{
  "strategy_type": "Iron Condor",
  "tickers": ["SPY", "QQQ"],
  "max_trades": 5,
  "min_pop": 70
}
```

Response:
```json
{
  "trades": [
    {
      "id": "uuid",
      "ticker": "SPY",
      "strategy": "Iron Condor",
      "legs": [...],
      "max_profit": 250,
      "max_loss": 750,
      "pop": 75,
      "reasoning": "High IV Rank in Normal regime..."
    }
  ]
}
```

### Risk Engine

#### Get Portfolio VaR
```bash
GET /api/v1/risk/var
```

Response:
```json
{
  "var_95": 5230.50,
  "var_99": 8450.25,
  "portfolio_value": 100000,
  "timestamp": "2025-11-12T14:30:00Z"
}
```

## Rate Limiting

API requests are rate-limited to:
- **Free tier:** 100 requests/minute
- **Pro tier:** 1000 requests/minute
- **Enterprise:** Custom limits

Rate limit headers:
```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 87
X-RateLimit-Reset: 1636728000
```

## Error Handling

All errors follow this format:

```json
{
  "success": false,
  "message": "Error description",
  "errors": ["Detailed error 1", "Detailed error 2"]
}
```

### Status Codes

| Code | Description |
|------|-------------|
| 200 | Success |
| 201 | Created |
| 400 | Bad Request |
| 401 | Unauthorized |
| 403 | Forbidden |
| 404 | Not Found |
| 429 | Too Many Requests |
| 500 | Internal Server Error |

## Pagination

List endpoints support pagination:

```bash
GET /api/v1/trades?page=2&page_size=50
```

Response includes pagination metadata:
```json
{
  "items": [...],
  "total": 250,
  "page": 2,
  "page_size": 50,
  "total_pages": 5
}
```

## Interactive API Documentation

Visit `/docs` for interactive Swagger UI documentation:
- http://localhost:8000/docs (development)
- https://api.hedgefundflow.com/docs (production)

## SDKs

Coming soon:
- Python SDK
- JavaScript/TypeScript SDK
- Go SDK

## Support

For API support:
- Email: api-support@hedgefundflow.com
- Slack: #api-support
- Documentation: https://docs.hedgefundflow.com
