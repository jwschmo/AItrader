'use client'

import { useState } from 'react'

interface Greeks {
  delta: number
  gamma: number
  theta: number
  vega: number
  rho: number
  price: number
}

interface OptionLeg {
  option_type: string
  action: string
  strike: number
  quantity: number
  expiry_date: string
  premium: number
  greeks: Greeks
}

interface Strategy {
  strategy_type: string
  ticker: string
  legs: OptionLeg[]
  total_delta: number
  total_gamma: number
  total_theta: number
  total_vega: number
  max_profit: number
  max_loss: number
  breakeven_points: number[]
  net_credit: number
  confidence: number
  reasoning: string[]
}

export default function TradesPage() {
  const [strategy, setStrategy] = useState<Strategy | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Form state
  const [ticker, setTicker] = useState('SPY')
  const [spotPrice, setSpotPrice] = useState('450')
  const [volatility, setVolatility] = useState('0.15')
  const [strategyType, setStrategyType] = useState('iron_condor')

  const generateStrategy = async () => {
    setLoading(true)
    setError(null)
    try {
      const endpoint = `http://localhost:8004/api/v1/strategies/${strategyType}?ticker=${ticker}&spot_price=${spotPrice}&volatility=${volatility}`
      const res = await fetch(endpoint)
      if (res.ok) {
        const data = await res.json()
        setStrategy(data)
      } else {
        const errorData = await res.json()
        setError(errorData.detail || 'Failed to generate strategy')
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to generate strategy')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen p-8">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-4xl font-bold mb-2">Trade Constructor</h1>
          <p className="text-muted-foreground">
            Generate options strategies with full Greeks analysis
          </p>
        </div>

        {/* Strategy Builder Form */}
        <div className="bg-card border border-border rounded-lg p-6 mb-8">
          <h2 className="text-xl font-semibold mb-4">Strategy Parameters</h2>

          <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-4">
            <div>
              <label className="block text-sm font-medium mb-2">Ticker</label>
              <input
                type="text"
                value={ticker}
                onChange={(e) => setTicker(e.target.value.toUpperCase())}
                className="w-full px-3 py-2 bg-background border border-border rounded-lg"
                placeholder="SPY"
              />
            </div>

            <div>
              <label className="block text-sm font-medium mb-2">Spot Price</label>
              <input
                type="number"
                value={spotPrice}
                onChange={(e) => setSpotPrice(e.target.value)}
                className="w-full px-3 py-2 bg-background border border-border rounded-lg"
                placeholder="450"
              />
            </div>

            <div>
              <label className="block text-sm font-medium mb-2">Volatility (IV)</label>
              <input
                type="number"
                step="0.01"
                value={volatility}
                onChange={(e) => setVolatility(e.target.value)}
                className="w-full px-3 py-2 bg-background border border-border rounded-lg"
                placeholder="0.15"
              />
            </div>

            <div>
              <label className="block text-sm font-medium mb-2">Strategy Type</label>
              <select
                value={strategyType}
                onChange={(e) => setStrategyType(e.target.value)}
                className="w-full px-3 py-2 bg-background border border-border rounded-lg"
              >
                <option value="iron-condor">Iron Condor</option>
                <option value="calendar-spread">Calendar Spread</option>
                <option value="butterfly">Butterfly</option>
              </select>
            </div>
          </div>

          <button
            onClick={generateStrategy}
            disabled={loading}
            className="w-full px-4 py-3 bg-primary text-primary-foreground rounded-lg hover:opacity-90 disabled:opacity-50"
          >
            {loading ? 'Generating Strategy...' : 'Generate Strategy'}
          </button>
        </div>

        {/* Error Message */}
        {error && (
          <div className="mb-6 p-4 rounded-lg border bg-red-500/10 border-red-500/20 text-red-500">
            {error}
          </div>
        )}

        {/* Strategy Display */}
        {strategy && (
          <>
            {/* Summary Cards */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
              <div className="bg-card border border-border rounded-lg p-6">
                <div className="text-sm text-muted-foreground mb-1">Max Profit</div>
                <div className="text-2xl font-bold text-green-500">
                  ${strategy.max_profit.toFixed(2)}
                </div>
              </div>

              <div className="bg-card border border-border rounded-lg p-6">
                <div className="text-sm text-muted-foreground mb-1">Max Loss</div>
                <div className="text-2xl font-bold text-red-500">
                  ${strategy.max_loss.toFixed(2)}
                </div>
              </div>

              <div className="bg-card border border-border rounded-lg p-6">
                <div className="text-sm text-muted-foreground mb-1">Net Credit/Debit</div>
                <div className={`text-2xl font-bold ${strategy.net_credit > 0 ? 'text-green-500' : 'text-red-500'}`}>
                  ${Math.abs(strategy.net_credit).toFixed(2)} {strategy.net_credit > 0 ? 'CR' : 'DB'}
                </div>
              </div>

              <div className="bg-card border border-border rounded-lg p-6">
                <div className="text-sm text-muted-foreground mb-1">Confidence</div>
                <div className="text-2xl font-bold">
                  {(strategy.confidence * 100).toFixed(0)}%
                </div>
              </div>
            </div>

            {/* Greeks Summary */}
            <div className="bg-card border border-border rounded-lg p-6 mb-8">
              <h2 className="text-xl font-semibold mb-4">Portfolio Greeks</h2>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
                <div>
                  <div className="text-sm text-muted-foreground mb-1">Delta</div>
                  <div className="text-xl font-semibold">{strategy.total_delta.toFixed(4)}</div>
                  <div className="text-xs text-muted-foreground">Directional exposure</div>
                </div>
                <div>
                  <div className="text-sm text-muted-foreground mb-1">Gamma</div>
                  <div className="text-xl font-semibold">{strategy.total_gamma.toFixed(4)}</div>
                  <div className="text-xs text-muted-foreground">Delta sensitivity</div>
                </div>
                <div>
                  <div className="text-sm text-muted-foreground mb-1">Theta</div>
                  <div className="text-xl font-semibold">{strategy.total_theta.toFixed(4)}</div>
                  <div className="text-xs text-muted-foreground">Time decay per day</div>
                </div>
                <div>
                  <div className="text-sm text-muted-foreground mb-1">Vega</div>
                  <div className="text-xl font-semibold">{strategy.total_vega.toFixed(4)}</div>
                  <div className="text-xs text-muted-foreground">Vol sensitivity</div>
                </div>
              </div>
            </div>

            {/* Strategy Legs */}
            <div className="bg-card border border-border rounded-lg p-6 mb-8">
              <h2 className="text-xl font-semibold mb-4">Option Legs</h2>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-border">
                      <th className="text-left py-3 px-4">Action</th>
                      <th className="text-left py-3 px-4">Type</th>
                      <th className="text-right py-3 px-4">Strike</th>
                      <th className="text-right py-3 px-4">Qty</th>
                      <th className="text-right py-3 px-4">Premium</th>
                      <th className="text-right py-3 px-4">Delta</th>
                      <th className="text-right py-3 px-4">Gamma</th>
                      <th className="text-right py-3 px-4">Theta</th>
                      <th className="text-right py-3 px-4">Vega</th>
                    </tr>
                  </thead>
                  <tbody>
                    {strategy.legs.map((leg, idx) => (
                      <tr key={idx} className="border-b border-border hover:bg-accent/50">
                        <td className="py-3 px-4">
                          <span className={`px-3 py-1 rounded-full text-sm font-medium ${
                            leg.action === 'buy'
                              ? 'bg-green-500/20 text-green-500'
                              : 'bg-red-500/20 text-red-500'
                          }`}>
                            {leg.action.toUpperCase()}
                          </span>
                        </td>
                        <td className="py-3 px-4 capitalize">{leg.option_type}</td>
                        <td className="text-right py-3 px-4 font-mono">${leg.strike.toFixed(1)}</td>
                        <td className="text-right py-3 px-4">{leg.quantity}</td>
                        <td className="text-right py-3 px-4 font-mono">
                          ${Math.abs(leg.premium).toFixed(2)}
                        </td>
                        <td className="text-right py-3 px-4 font-mono">{leg.greeks.delta.toFixed(4)}</td>
                        <td className="text-right py-3 px-4 font-mono">{leg.greeks.gamma.toFixed(4)}</td>
                        <td className="text-right py-3 px-4 font-mono">{leg.greeks.theta.toFixed(4)}</td>
                        <td className="text-right py-3 px-4 font-mono">{leg.greeks.vega.toFixed(4)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Breakeven Points */}
            <div className="bg-card border border-border rounded-lg p-6 mb-8">
              <h2 className="text-xl font-semibold mb-4">Breakeven Analysis</h2>
              <div className="space-y-2">
                <p className="text-muted-foreground">
                  This strategy will be profitable if {ticker} stays between:
                </p>
                {strategy.breakeven_points.map((point, idx) => (
                  <div key={idx} className="text-lg font-semibold">
                    Breakeven {idx + 1}: ${point.toFixed(2)}
                  </div>
                ))}
              </div>
            </div>

            {/* Strategy Reasoning */}
            <div className="bg-card border border-border rounded-lg p-6">
              <h2 className="text-xl font-semibold mb-4">Strategy Analysis</h2>
              <ul className="space-y-2">
                {strategy.reasoning.map((reason, idx) => (
                  <li key={idx} className="text-muted-foreground">
                    • {reason}
                  </li>
                ))}
              </ul>
            </div>
          </>
        )}

        {!strategy && !error && !loading && (
          <div className="bg-card border border-border rounded-lg p-12 text-center">
            <p className="text-muted-foreground mb-4">
              Configure your strategy parameters above and click &quot;Generate Strategy&quot; to begin
            </p>
            <p className="text-sm text-muted-foreground">
              Supports Iron Condor, Calendar Spread, and Butterfly strategies
            </p>
          </div>
        )}
      </div>
    </div>
  )
}
