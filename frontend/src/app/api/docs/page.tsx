export default function ApiDocsPage() {
  const services = [
    {
      name: 'Macro Engine',
      port: 8001,
      description: 'VIX complex analysis, volatility regime classification, and trading signals',
      endpoints: ['GET /health', 'GET /api/v1/regime/current', 'POST /api/v1/regime/calculate', 'GET /api/v1/regime/history'],
    },
    {
      name: 'RRG Service',
      port: 8002,
      description: 'Sector rotation analysis with Relative Strength and momentum tracking',
      endpoints: ['GET /health', 'GET /api/v1/rrg/latest', 'GET /api/v1/rrg/history', 'POST /api/v1/rrg/calculate'],
    },
    {
      name: 'Vol Surface',
      port: 8003,
      description: 'IV Rank calculation and volatility surface modeling',
      endpoints: ['GET /health', 'GET /api/v1/volsurface/iv-rank', 'GET /api/v1/volsurface/skew'],
    },
    {
      name: 'Trade Constructor',
      port: 8004,
      description: 'Options strategy generation with Black-Scholes pricing and full Greeks',
      endpoints: ['GET /health', 'POST /api/v1/trades/suggest', 'GET /api/v1/strategies/iron-condor', 'GET /api/v1/strategies/calendar-spread', 'GET /api/v1/strategies/butterfly'],
    },
    {
      name: 'Risk Engine',
      port: 8005,
      description: 'Portfolio risk management with VaR, CVaR, and compliance monitoring',
      endpoints: ['GET /health', 'POST /api/v1/risk/var', 'POST /api/v1/risk/exposure', 'POST /api/v1/compliance', 'GET /api/v1/limits'],
    },
    {
      name: 'Data Ingestion',
      port: 8006,
      description: 'Market data fetching and TimescaleDB storage',
      endpoints: ['GET /health', 'POST /api/v1/ingest/market-data', 'GET /api/v1/data/status'],
    },
    {
      name: 'Backtesting',
      port: 8007,
      description: 'Historical strategy simulation with performance metrics',
      endpoints: ['GET /health', 'POST /api/v1/backtest', 'GET /api/v1/strategies'],
    },
  ]

  return (
    <div className="min-h-screen p-8">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-4xl font-bold mb-2">API Documentation</h1>
          <p className="text-muted-foreground">
            RESTful API documentation for all backend services
          </p>
        </div>

        {/* Services Grid */}
        <div className="grid grid-cols-1 gap-6">
          {services.map((service) => (
            <div key={service.port} className="bg-card border border-border rounded-lg p-6">
              <div className="flex items-start justify-between mb-4">
                <div>
                  <h2 className="text-2xl font-semibold mb-2">{service.name}</h2>
                  <p className="text-muted-foreground mb-2">{service.description}</p>
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-mono bg-accent px-2 py-1 rounded">
                      Port {service.port}
                    </span>
                    <span className="text-sm text-muted-foreground">
                      Base URL: http://localhost:{service.port}
                    </span>
                  </div>
                </div>
                <a
                  href={`http://localhost:${service.port}/docs`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:opacity-90 transition-opacity"
                >
                  View Swagger Docs
                </a>
              </div>

              {/* Key Endpoints */}
              <div className="mt-4">
                <h3 className="text-sm font-semibold mb-2">Key Endpoints:</h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                  {service.endpoints.map((endpoint, idx) => (
                    <div key={idx} className="text-sm font-mono bg-background px-3 py-2 rounded border border-border">
                      {endpoint}
                    </div>
                  ))}
                </div>
              </div>
            </div>
          ))}
        </div>

        {/* Quick Links */}
        <div className="mt-8 bg-card border border-border rounded-lg p-6">
          <h2 className="text-xl font-semibold mb-4">Quick Links</h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {services.map((service) => (
              <a
                key={service.port}
                href={`http://localhost:${service.port}/docs`}
                target="_blank"
                rel="noopener noreferrer"
                className="p-4 border border-border rounded-lg hover:border-primary transition-colors text-center"
              >
                <div className="font-semibold mb-1">{service.name}</div>
                <div className="text-xs text-muted-foreground">:{service.port}/docs</div>
              </a>
            ))}
          </div>
        </div>

        {/* OpenAPI/Swagger Info */}
        <div className="mt-8 bg-blue-500/10 border border-blue-500/20 rounded-lg p-6">
          <h2 className="text-xl font-semibold mb-2">📘 About the API Documentation</h2>
          <div className="space-y-2 text-sm">
            <p>
              All services are built with <strong>FastAPI</strong> and provide interactive API documentation via <strong>Swagger UI</strong>.
            </p>
            <p>
              Each service documentation page includes:
            </p>
            <ul className="list-disc list-inside ml-4 space-y-1">
              <li>Complete endpoint specifications</li>
              <li>Request/response schemas with examples</li>
              <li>Interactive &quot;Try it out&quot; functionality</li>
              <li>Authentication requirements (if any)</li>
              <li>Automatic OpenAPI 3.0 schema generation</li>
            </ul>
            <p className="mt-4">
              <strong>Alternative format:</strong> Each service also provides ReDoc documentation at <code className="bg-background px-2 py-1 rounded">/redoc</code>
            </p>
          </div>
        </div>

        {/* Usage Examples */}
        <div className="mt-8 bg-card border border-border rounded-lg p-6">
          <h2 className="text-xl font-semibold mb-4">Example API Calls</h2>

          <div className="space-y-6">
            <div>
              <h3 className="text-sm font-semibold mb-2">Generate Iron Condor Strategy:</h3>
              <pre className="bg-background p-4 rounded-lg overflow-x-auto text-sm">
                <code>{`curl -X GET "http://localhost:8004/api/v1/strategies/iron-condor?ticker=SPY&spot_price=450&volatility=0.15" \\
  -H "accept: application/json"`}</code>
              </pre>
            </div>

            <div>
              <h3 className="text-sm font-semibold mb-2">Calculate Portfolio VaR:</h3>
              <pre className="bg-background p-4 rounded-lg overflow-x-auto text-sm">
                <code>{`curl -X POST "http://localhost:8005/api/v1/risk/var" \\
  -H "Content-Type: application/json" \\
  -d '{
    "positions": [
      {"ticker": "SPY", "quantity": 100, "current_price": 450, "delta": 1.0}
    ],
    "portfolio_volatility": 0.15
  }'`}</code>
              </pre>
            </div>

            <div>
              <h3 className="text-sm font-semibold mb-2">Run Backtest:</h3>
              <pre className="bg-background p-4 rounded-lg overflow-x-auto text-sm">
                <code>{`curl -X POST "http://localhost:8007/api/v1/backtest" \\
  -H "Content-Type: application/json" \\
  -d '{
    "ticker": "SPY",
    "strategy_type": "iron_condor",
    "start_date": "2024-01-01",
    "end_date": "2024-12-31",
    "initial_capital": 100000
  }'`}</code>
              </pre>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
