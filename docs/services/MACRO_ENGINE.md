# Macro Engine Service

## Overview

The Macro Engine analyzes the VIX complex and classifies the current volatility regime. It provides actionable trading signals based on market volatility conditions.

## Volatility Regimes

### Complacent (VIX < 15)
- **Characteristics**: Low volatility, market complacency
- **Bias**: Sell volatility
- **Strategies**: Iron Condors, Credit Spreads, Short Strangles
- **Risk**: Complacency can end abruptly

### Normal (VIX 15-20)
- **Characteristics**: Average volatility range
- **Bias**: Neutral
- **Strategies**: Iron Condors, Calendar Spreads
- **Risk**: Can move to elevated quickly

### Elevated (VIX 20-30)
- **Characteristics**: Above-average volatility, market uncertainty
- **Bias**: Buy volatility
- **Strategies**: Long Straddles, Debit Spreads
- **Risk**: Mean reversion possible

### Crisis (VIX > 30)
- **Characteristics**: Extreme volatility, market stress
- **Bias**: Defensive
- **Strategies**: Cash, Protective Puts
- **Risk**: Avoid complex strategies

## API Endpoints

### GET /api/v1/regime/current
Get current volatility regime classification with trading signal.

**Response:**
```json
{
  "regime": "Normal",
  "regime_score": 42.5,
  "vix": 16.5,
  "vvix": 82.3,
  "vix9d": 15.8,
  "vix3m": 17.2,
  "term_structure": "Contango",
  "term_spread": 0.7,
  "vrp": 3.3,
  "spy_realized_vol": 13.2,
  "vix_change_1d": -0.5,
  "vix_change_5d": 1.2,
  "vix_change_20d": -2.1,
  "timestamp": "2025-11-12T14:30:00Z",
  "trading_signal": {
    "regime": "Normal",
    "bias": "neutral",
    "strategy_preference": ["iron_condor", "calendar_spread"],
    "reasoning": [
      "VIX at 16.5 (normal range)",
      "Term structure: Contango (0.7 points)"
    ]
  }
}
```

### GET /api/v1/regime/history
Get historical regime classifications.

**Query Parameters:**
- `start_date`: Start date (optional)
- `end_date`: End date (optional)
- `limit`: Maximum records (1-1000, default: 100)

**Example:**
```bash
curl "http://localhost:8001/api/v1/regime/history?limit=30"
```

### GET /api/v1/vix/current
Get current VIX complex data.

### GET /api/v1/vix/history
Get historical VIX complex data.

### POST /api/v1/analyze
Perform real-time VIX analysis with custom values.

**Request Body:**
```json
{
  "vix": 18.5,
  "vvix": 85.0,
  "vix3m": 19.2,
  "spy_realized_vol": 14.5
}
```

**Response:**
```json
{
  "regime": "Normal",
  "regime_score": 45.2,
  "term_structure": "Contango",
  "vrp": 4.0,
  "confidence": 0.95,
  "trading_signal": {
    "bias": "neutral",
    "strategy_preference": ["iron_condor", "calendar_spread"],
    "reasoning": ["VIX at 18.5 (normal range)", "High VRP suggests premium"]
  }
}
```

## VIX Analysis Components

### 1. Regime Classification
Based on multiple factors:
- **VIX Level**: Primary classification factor
- **VVIX**: Volatility of volatility (uncertainty)
- **Term Structure**: Contango vs Backwardation
- **VRP**: Volatility Risk Premium (IV - RV)

### 2. Regime Score (0-100)
- **0-25**: Complacent range
- **25-50**: Normal range
- **50-75**: Elevated range
- **75-100**: Crisis range

Higher scores indicate more stress/uncertainty.

### 3. Term Structure Analysis
```
Contango: VIX3M > VIX (normal, calm markets)
Backwardation: VIX3M < VIX (stress, fear)
Flat: VIX3M ≈ VIX (neutral)
```

**Interpretation:**
- **Steep Contango**: Market is complacent, short-term vol lower than long-term
- **Backwardation**: Market expects near-term stress, short-term vol higher

### 4. Volatility Risk Premium (VRP)
```
VRP = VIX - Realized Volatility
```

**Interpretation:**
- **VRP > 3**: Options are expensive relative to realized vol (sell vol)
- **VRP < 0**: Options are cheap (buy vol)
- **VRP 0-3**: Fair pricing

### 5. Change Metrics
- **1-day change**: Immediate trend
- **5-day change**: Short-term trend
- **20-day change**: Medium-term trend

## Celery Tasks

### classify_regime_task
- **Schedule**: Every 30 minutes
- **Purpose**: Classify current regime and store in database
- **Output**: Updates `volatility_regime` table

## Database Schema

### volatility_regime
```sql
CREATE TABLE volatility_regime (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMP NOT NULL UNIQUE,
    regime VARCHAR(20) NOT NULL,
    regime_score FLOAT NOT NULL,
    vix FLOAT NOT NULL,
    vvix FLOAT NOT NULL,
    vix9d FLOAT,
    vix3m FLOAT,
    term_structure VARCHAR(20) NOT NULL,
    term_spread FLOAT,
    vrp FLOAT,
    spy_realized_vol FLOAT,
    vix_change_1d FLOAT,
    vix_change_5d FLOAT,
    vix_change_20d FLOAT,
    created_at TIMESTAMP DEFAULT NOW()
);
```

## Trading Signal Logic

### Complacent Regime
```python
if vix < 15:
    bias = "sell_volatility"
    strategies = ["iron_condor", "credit_spread", "short_strangle"]

    if vrp > 3:
        # Premium is rich, favorable for selling
        confidence += 0.2
```

### Normal Regime
```python
if 15 <= vix < 20:
    bias = "neutral"
    strategies = ["iron_condor", "calendar_spread"]
    # Balanced approach
```

### Elevated Regime
```python
if 20 <= vix < 30:
    bias = "buy_volatility"
    strategies = ["long_straddle", "debit_spread"]

    if term_structure == "Backwardation":
        # Market is stressed
        confidence += 0.1
```

### Crisis Regime
```python
if vix >= 30:
    bias = "defensive"
    strategies = ["cash", "protective_puts"]
    # Capital preservation mode
```

## Configuration

Regime thresholds can be configured in `.env`:

```bash
# Volatility Regime Thresholds
VIX_COMPLACENT_THRESHOLD=15
VIX_NORMAL_MIN=15
VIX_NORMAL_MAX=20
VIX_ELEVATED_MIN=20
VIX_ELEVATED_MAX=30
VIX_CRISIS_THRESHOLD=30
```

## Testing

```bash
# Get current regime
curl http://localhost:8001/api/v1/regime/current

# Get regime history (last 30 days)
curl "http://localhost:8001/api/v1/regime/history?limit=100"

# Analyze custom VIX values
curl -X POST http://localhost:8001/api/v1/analyze \
  -H "Content-Type: application/json" \
  -d '{"vix": 25.0, "vvix": 95.0, "vix3m": 22.0}'

# Get current VIX complex
curl http://localhost:8001/api/v1/vix/current

# Get VIX history
curl "http://localhost:8001/api/v1/vix/history?limit=50"
```

## Integration with Other Services

### Trade Constructor
The Trade Constructor service queries the Macro Engine to filter trade ideas:

```python
# Get current regime
regime = await http_client.get("http://macro-engine:8001/api/v1/regime/current")

# Filter strategies based on regime
if regime["bias"] == "sell_volatility":
    strategies = ["iron_condor", "credit_spread"]
elif regime["bias"] == "buy_volatility":
    strategies = ["long_straddle", "debit_spread"]
```

### Risk Engine
The Risk Engine adjusts position sizing based on regime:

```python
# Get regime score
regime_score = regime["regime_score"]

# Reduce position size in elevated/crisis regimes
if regime_score > 50:
    position_size *= (100 - regime_score) / 100
```

## Monitoring

- **Health Check**: `GET /health`
- **Prometheus Metrics**: `/metrics`
- **Logs**: Service logs via Docker/K8s

## Best Practices

1. **Don't fight the regime**: Align strategies with current market conditions
2. **Watch term structure**: Backwardation is a warning signal
3. **Monitor VRP**: High VRP favors selling, low VRP favors buying
4. **Use regime score**: Fine-tune position sizing based on score
5. **Track changes**: Rapid VIX increases warrant caution

## References

- [CBOE VIX White Paper](https://www.cboe.com/tradable_products/vix/)
- [Understanding VVIX](https://www.cboe.com/tradable_products/vix/vvix-volatility-index/)
- [VIX Term Structure](https://www.cboe.com/us/futures/market_statistics/historical_data/)
