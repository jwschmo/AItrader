'use client'

import { useState } from 'react'

interface Position {
  ticker: string
  quantity: number
  current_price: number
  delta: number
  gamma: number
  vega: number
  theta: number
}

interface VaRData {
  var_1day_95: number
  var_1day_99: number
  var_10day_95: number
  var_10day_99: number
  expected_shortfall_95: number
  portfolio_value: number
  method: string
}

interface ExposureData {
  total_delta: number
  total_gamma: number
  total_vega: number
  total_theta: number
  portfolio_value: number
  delta_percent: number
}

interface ComplianceCheck {
  check_name: string
  passed: boolean
  current_value: number
  limit: number
  severity: string
  message: string
}

interface ComplianceData {
  overall_status: string
  checks: ComplianceCheck[]
  timestamp: string
}

export default function RiskPage() {
  const [varData, setVarData] = useState<VaRData | null>(null)
  const [exposureData, setExposureData] = useState<ExposureData | null>(null)
  const [complianceData, setComplianceData] = useState<ComplianceData | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Sample positions for demo
  const [positions, setPositions] = useState<Position[]>([
    { ticker: 'SPY', quantity: 100, current_price: 450, delta: 1.0, gamma: 0, vega: 0, theta: 0 },
  ])

  const addPosition = () => {
    setPositions([
      ...positions,
      { ticker: 'SPY', quantity: 10, current_price: 450, delta: 0.5, gamma: 0.01, vega: 5, theta: -0.5 },
    ])
  }

  const removePosition = (index: number) => {
    setPositions(positions.filter((_, i) => i !== index))
  }

  const updatePosition = (index: number, field: keyof Position, value: string | number) => {
    const updated = [...positions]
    updated[index] = { ...updated[index], [field]: value }
    setPositions(updated)
  }

  const calculateRisk = async () => {
    setLoading(true)
    setError(null)

    try {
      const payload = {
        positions: positions,
        portfolio_volatility: 0.15,
      }

      const [varRes, expRes, compRes] = await Promise.all([
        fetch('http://localhost:8005/api/v1/risk/var', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        }),
        fetch('http://localhost:8005/api/v1/risk/exposure', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        }),
        fetch('http://localhost:8005/api/v1/compliance', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        }),
      ])

      if (varRes.ok && expRes.ok && compRes.ok) {
        setVarData(await varRes.json())
        setExposureData(await expRes.json())
        setComplianceData(await compRes.json())
      } else {
        setError('Failed to calculate risk metrics')
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to calculate risk')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen p-8">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-4xl font-bold mb-2">Risk Engine</h1>
          <p className="text-muted-foreground">
            Portfolio risk monitoring, VaR calculation, and compliance checks
          </p>
        </div>

        {/* Positions Input */}
        <div className="bg-card border border-border rounded-lg p-6 mb-8">
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-xl font-semibold">Portfolio Positions</h2>
            <button
              onClick={addPosition}
              className="px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:opacity-90"
            >
              Add Position
            </button>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-border">
                  <th className="text-left py-3 px-4">Ticker</th>
                  <th className="text-right py-3 px-4">Quantity</th>
                  <th className="text-right py-3 px-4">Price</th>
                  <th className="text-right py-3 px-4">Delta</th>
                  <th className="text-right py-3 px-4">Gamma</th>
                  <th className="text-right py-3 px-4">Vega</th>
                  <th className="text-right py-3 px-4">Theta</th>
                  <th className="text-center py-3 px-4">Actions</th>
                </tr>
              </thead>
              <tbody>
                {positions.map((pos, idx) => (
                  <tr key={idx} className="border-b border-border">
                    <td className="py-3 px-4">
                      <input
                        type="text"
                        value={pos.ticker}
                        onChange={(e) => updatePosition(idx, 'ticker', e.target.value.toUpperCase())}
                        className="w-20 px-2 py-1 bg-background border border-border rounded"
                      />
                    </td>
                    <td className="text-right py-3 px-4">
                      <input
                        type="number"
                        value={pos.quantity}
                        onChange={(e) => updatePosition(idx, 'quantity', parseFloat(e.target.value))}
                        className="w-20 px-2 py-1 bg-background border border-border rounded text-right"
                      />
                    </td>
                    <td className="text-right py-3 px-4">
                      <input
                        type="number"
                        value={pos.current_price}
                        onChange={(e) => updatePosition(idx, 'current_price', parseFloat(e.target.value))}
                        className="w-24 px-2 py-1 bg-background border border-border rounded text-right"
                      />
                    </td>
                    <td className="text-right py-3 px-4">
                      <input
                        type="number"
                        step="0.01"
                        value={pos.delta}
                        onChange={(e) => updatePosition(idx, 'delta', parseFloat(e.target.value))}
                        className="w-20 px-2 py-1 bg-background border border-border rounded text-right"
                      />
                    </td>
                    <td className="text-right py-3 px-4">
                      <input
                        type="number"
                        step="0.001"
                        value={pos.gamma}
                        onChange={(e) => updatePosition(idx, 'gamma', parseFloat(e.target.value))}
                        className="w-20 px-2 py-1 bg-background border border-border rounded text-right"
                      />
                    </td>
                    <td className="text-right py-3 px-4">
                      <input
                        type="number"
                        step="0.1"
                        value={pos.vega}
                        onChange={(e) => updatePosition(idx, 'vega', parseFloat(e.target.value))}
                        className="w-20 px-2 py-1 bg-background border border-border rounded text-right"
                      />
                    </td>
                    <td className="text-right py-3 px-4">
                      <input
                        type="number"
                        step="0.1"
                        value={pos.theta}
                        onChange={(e) => updatePosition(idx, 'theta', parseFloat(e.target.value))}
                        className="w-20 px-2 py-1 bg-background border border-border rounded text-right"
                      />
                    </td>
                    <td className="text-center py-3 px-4">
                      <button
                        onClick={() => removePosition(idx)}
                        className="px-3 py-1 text-sm bg-red-500/20 text-red-500 rounded hover:bg-red-500/30"
                      >
                        Remove
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <button
            onClick={calculateRisk}
            disabled={loading || positions.length === 0}
            className="w-full mt-4 px-4 py-3 bg-primary text-primary-foreground rounded-lg hover:opacity-90 disabled:opacity-50"
          >
            {loading ? 'Calculating...' : 'Calculate Risk Metrics'}
          </button>
        </div>

        {/* Error Message */}
        {error && (
          <div className="mb-6 p-4 rounded-lg border bg-red-500/10 border-red-500/20 text-red-500">
            {error}
          </div>
        )}

        {/* Results */}
        {varData && exposureData && complianceData && (
          <>
            {/* Compliance Status */}
            <div className={`border rounded-lg p-6 mb-8 ${
              complianceData.overall_status === 'compliant'
                ? 'bg-green-500/10 border-green-500/20'
                : complianceData.overall_status === 'warning'
                ? 'bg-yellow-500/10 border-yellow-500/20'
                : 'bg-red-500/10 border-red-500/20'
            }`}>
              <h2 className="text-xl font-semibold mb-4">
                Compliance Status: <span className="capitalize">{complianceData.overall_status}</span>
              </h2>
              <div className="space-y-3">
                {complianceData.checks.map((check, idx) => (
                  <div key={idx} className="flex items-center justify-between p-3 bg-card border border-border rounded-lg">
                    <div>
                      <div className="font-medium">{check.check_name}</div>
                      <div className="text-sm text-muted-foreground">{check.message}</div>
                    </div>
                    <div>
                      {check.passed ? (
                        <span className="px-3 py-1 rounded-full text-sm font-medium bg-green-500/20 text-green-500">
                          PASS
                        </span>
                      ) : (
                        <span className={`px-3 py-1 rounded-full text-sm font-medium ${
                          check.severity === 'critical'
                            ? 'bg-red-500/20 text-red-500'
                            : 'bg-yellow-500/20 text-yellow-500'
                        }`}>
                          {check.severity === 'critical' ? 'VIOLATION' : 'WARNING'}
                        </span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* VaR Metrics */}
            <div className="bg-card border border-border rounded-lg p-6 mb-8">
              <h2 className="text-xl font-semibold mb-4">Value at Risk (VaR)</h2>
              <div className="grid grid-cols-2 md:grid-cols-5 gap-6">
                <div>
                  <div className="text-sm text-muted-foreground mb-1">Portfolio Value</div>
                  <div className="text-2xl font-bold">
                    ${varData.portfolio_value.toLocaleString()}
                  </div>
                </div>
                <div>
                  <div className="text-sm text-muted-foreground mb-1">1-Day VaR (95%)</div>
                  <div className="text-2xl font-bold text-red-500">
                    ${varData.var_1day_95.toLocaleString()}
                  </div>
                </div>
                <div>
                  <div className="text-sm text-muted-foreground mb-1">1-Day VaR (99%)</div>
                  <div className="text-2xl font-bold text-red-500">
                    ${varData.var_1day_99.toLocaleString()}
                  </div>
                </div>
                <div>
                  <div className="text-sm text-muted-foreground mb-1">10-Day VaR (95%)</div>
                  <div className="text-2xl font-bold text-red-500">
                    ${varData.var_10day_95.toLocaleString()}
                  </div>
                </div>
                <div>
                  <div className="text-sm text-muted-foreground mb-1">Expected Shortfall</div>
                  <div className="text-2xl font-bold text-red-500">
                    ${varData.expected_shortfall_95.toLocaleString()}
                  </div>
                </div>
              </div>
              <p className="mt-4 text-sm text-muted-foreground">
                VaR represents the maximum expected loss at given confidence levels. Expected Shortfall is the average loss beyond VaR.
              </p>
            </div>

            {/* Portfolio Greeks Exposure */}
            <div className="bg-card border border-border rounded-lg p-6">
              <h2 className="text-xl font-semibold mb-4">Portfolio Exposure (Greeks)</h2>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
                <div>
                  <div className="text-sm text-muted-foreground mb-1">Total Delta</div>
                  <div className="text-2xl font-bold">
                    ${exposureData.total_delta.toLocaleString()}
                  </div>
                  <div className="text-xs text-muted-foreground">
                    ({exposureData.delta_percent.toFixed(1)}% of portfolio)
                  </div>
                </div>
                <div>
                  <div className="text-sm text-muted-foreground mb-1">Total Gamma</div>
                  <div className="text-2xl font-bold">
                    {exposureData.total_gamma.toFixed(4)}
                  </div>
                  <div className="text-xs text-muted-foreground">Delta change per $1 move</div>
                </div>
                <div>
                  <div className="text-sm text-muted-foreground mb-1">Total Vega</div>
                  <div className="text-2xl font-bold">
                    ${exposureData.total_vega.toLocaleString()}
                  </div>
                  <div className="text-xs text-muted-foreground">Per 1% vol change</div>
                </div>
                <div>
                  <div className="text-sm text-muted-foreground mb-1">Total Theta</div>
                  <div className="text-2xl font-bold">
                    ${exposureData.total_theta.toLocaleString()}
                  </div>
                  <div className="text-xs text-muted-foreground">Per day time decay</div>
                </div>
              </div>
            </div>
          </>
        )}

        {!varData && !error && !loading && (
          <div className="bg-card border border-border rounded-lg p-12 text-center">
            <p className="text-muted-foreground mb-4">
              Add positions to your portfolio and click &quot;Calculate Risk Metrics&quot; to begin
            </p>
            <p className="text-sm text-muted-foreground">
              Track VaR, exposure, and compliance in real-time
            </p>
          </div>
        )}
      </div>
    </div>
  )
}
