'use client'

import { useEffect, useState } from 'react'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, ReferenceLine } from 'recharts'

interface RegimeData {
  regime: string
  regime_score: number
  vix: number
  vvix: number
  vix9d: number
  vix3m: number
  term_structure: string
  term_spread: number
  vrp: number
  spy_realized_vol: number
  vix_change_1d: number | null
  vix_change_5d: number | null
  vix_change_20d: number | null
  timestamp: string
  trading_signal: {
    regime: string
    bias: string
    strategy_preference: string[]
    reasoning: string[]
  }
}

interface VIXHistory {
  timestamp: string
  vix: number
  vvix: number
  vix3m: number
  term_structure: string
  vrp: number
}

const REGIME_COLORS = {
  Low: '#10b981',        // green
  Normal: '#3b82f6',     // blue
  Elevated: '#f59e0b',   // amber
  High: '#ef4444',       // red
  'Extreme Stress': '#7c2d12', // dark red
}

const BIAS_COLORS = {
  bullish: '#10b981',
  neutral: '#6b7280',
  bearish: '#ef4444',
}

export default function MacroPage() {
  const [regime, setRegime] = useState<RegimeData | null>(null)
  const [history, setHistory] = useState<VIXHistory[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    fetchData()
    const interval = setInterval(fetchData, 60000) // Refresh every 60s
    return () => clearInterval(interval)
  }, [])

  const fetchData = async () => {
    try {
      const [regimeRes, historyRes] = await Promise.all([
        fetch('http://localhost:8001/api/v1/regime/current'),
        fetch('http://localhost:8001/api/v1/regime/history?limit=30'),
      ])

      if (regimeRes.ok) {
        const regimeData = await regimeRes.json()
        setRegime(regimeData)
      }

      if (historyRes.ok) {
        const historyData = await historyRes.json()
        setHistory(historyData.regimes || [])
      }

      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch data')
    }
  }

  const calculateRegime = async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await fetch('http://localhost:8001/api/v1/regime/calculate', {
        method: 'POST',
      })
      if (res.ok) {
        await fetchData()
      } else {
        const data = await res.json()
        setError(data.detail || 'Failed to calculate regime')
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to calculate')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen p-8">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-8 flex justify-between items-start">
          <div>
            <h1 className="text-4xl font-bold mb-2">Macro & Volatility Regime</h1>
            <p className="text-muted-foreground">
              VIX analysis, term structure, and regime classification
            </p>
          </div>
          <button
            onClick={calculateRegime}
            disabled={loading}
            className="px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:opacity-90 disabled:opacity-50"
          >
            {loading ? 'Calculating...' : 'Recalculate Regime'}
          </button>
        </div>

        {/* Error Message */}
        {error && (
          <div className="mb-6 p-4 rounded-lg border bg-red-500/10 border-red-500/20 text-red-500">
            {error}
          </div>
        )}

        {regime && (
          <>
            {/* Current Regime Card */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
              {/* Regime Status */}
              <div className="md:col-span-2 bg-card border border-border rounded-lg p-6">
                <h2 className="text-xl font-semibold mb-4">Current Regime</h2>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
                  <div className="text-center">
                    <div className="text-3xl font-bold mb-1" style={{ color: REGIME_COLORS[regime.regime as keyof typeof REGIME_COLORS] }}>
                      {regime.regime}
                    </div>
                    <div className="text-sm text-muted-foreground">Volatility Regime</div>
                  </div>
                  <div className="text-center">
                    <div className="text-3xl font-bold mb-1">{regime.regime_score.toFixed(1)}</div>
                    <div className="text-sm text-muted-foreground">Regime Score</div>
                  </div>
                  <div className="text-center">
                    <div className="text-3xl font-bold mb-1">{regime.vix.toFixed(2)}</div>
                    <div className="text-sm text-muted-foreground">VIX</div>
                  </div>
                  <div className="text-center">
                    <div className="text-3xl font-bold mb-1">{regime.term_structure}</div>
                    <div className="text-sm text-muted-foreground">Term Structure</div>
                  </div>
                </div>

                {/* VIX Complex */}
                <div className="grid grid-cols-2 md:grid-cols-5 gap-4 pt-4 border-t border-border">
                  <div>
                    <div className="text-sm text-muted-foreground">VVIX</div>
                    <div className="text-xl font-semibold">{regime.vvix.toFixed(2)}</div>
                  </div>
                  <div>
                    <div className="text-sm text-muted-foreground">VIX9D</div>
                    <div className="text-xl font-semibold">{regime.vix9d.toFixed(2)}</div>
                  </div>
                  <div>
                    <div className="text-sm text-muted-foreground">VIX3M</div>
                    <div className="text-xl font-semibold">{regime.vix3m.toFixed(2)}</div>
                  </div>
                  <div>
                    <div className="text-sm text-muted-foreground">Term Spread</div>
                    <div className="text-xl font-semibold">{regime.term_spread.toFixed(2)}</div>
                  </div>
                  <div>
                    <div className="text-sm text-muted-foreground">VRP</div>
                    <div className="text-xl font-semibold">{regime.vrp.toFixed(2)}%</div>
                  </div>
                </div>
              </div>

              {/* Trading Signal */}
              <div className="bg-card border border-border rounded-lg p-6">
                <h2 className="text-xl font-semibold mb-4">Trading Signal</h2>
                <div className="mb-4">
                  <div className="text-sm text-muted-foreground mb-1">Bias</div>
                  <div
                    className="text-2xl font-bold capitalize"
                    style={{ color: BIAS_COLORS[regime.trading_signal.bias as keyof typeof BIAS_COLORS] }}
                  >
                    {regime.trading_signal.bias}
                  </div>
                </div>
                <div className="mb-4">
                  <div className="text-sm text-muted-foreground mb-2">Preferred Strategies</div>
                  <div className="flex flex-wrap gap-2">
                    {regime.trading_signal.strategy_preference.map((strategy) => (
                      <span
                        key={strategy}
                        className="px-3 py-1 bg-primary/20 text-primary rounded-full text-sm"
                      >
                        {strategy.replace('_', ' ')}
                      </span>
                    ))}
                  </div>
                </div>
                <div>
                  <div className="text-sm text-muted-foreground mb-2">Reasoning</div>
                  <ul className="text-sm space-y-1">
                    {regime.trading_signal.reasoning.map((reason, idx) => (
                      <li key={idx} className="text-muted-foreground">• {reason}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>

            {/* VIX Changes */}
            <div className="bg-card border border-border rounded-lg p-6 mb-8">
              <h2 className="text-xl font-semibold mb-4">VIX Changes</h2>
              <div className="grid grid-cols-3 gap-4">
                <div className="text-center">
                  <div className="text-sm text-muted-foreground mb-1">1 Day</div>
                  <div
                    className={`text-2xl font-bold ${
                      (regime.vix_change_1d || 0) > 0 ? 'text-red-500' :
                      (regime.vix_change_1d || 0) < 0 ? 'text-green-500' : ''
                    }`}
                  >
                    {regime.vix_change_1d !== null ?
                      `${regime.vix_change_1d > 0 ? '+' : ''}${regime.vix_change_1d.toFixed(2)}%` :
                      'N/A'
                    }
                  </div>
                </div>
                <div className="text-center">
                  <div className="text-sm text-muted-foreground mb-1">5 Day</div>
                  <div
                    className={`text-2xl font-bold ${
                      (regime.vix_change_5d || 0) > 0 ? 'text-red-500' :
                      (regime.vix_change_5d || 0) < 0 ? 'text-green-500' : ''
                    }`}
                  >
                    {regime.vix_change_5d !== null ?
                      `${regime.vix_change_5d > 0 ? '+' : ''}${regime.vix_change_5d.toFixed(2)}%` :
                      'N/A'
                    }
                  </div>
                </div>
                <div className="text-center">
                  <div className="text-sm text-muted-foreground mb-1">20 Day</div>
                  <div
                    className={`text-2xl font-bold ${
                      (regime.vix_change_20d || 0) > 0 ? 'text-red-500' :
                      (regime.vix_change_20d || 0) < 0 ? 'text-green-500' : ''
                    }`}
                  >
                    {regime.vix_change_20d !== null ?
                      `${regime.vix_change_20d > 0 ? '+' : ''}${regime.vix_change_20d.toFixed(2)}%` :
                      'N/A'
                    }
                  </div>
                </div>
              </div>
            </div>

            {/* Historical Chart */}
            {history.length > 0 && (
              <div className="bg-card border border-border rounded-lg p-6">
                <h2 className="text-xl font-semibold mb-4">Regime History (30 days)</h2>
                <ResponsiveContainer width="100%" height={400}>
                  <LineChart data={history}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#333" />
                    <XAxis
                      dataKey="timestamp"
                      stroke="#888"
                      tickFormatter={(value) => new Date(value).toLocaleDateString()}
                    />
                    <YAxis stroke="#888" />
                    <Tooltip
                      contentStyle={{ backgroundColor: '#1a1a1a', border: '1px solid #333' }}
                      labelFormatter={(value) => new Date(value).toLocaleString()}
                    />
                    <Legend />
                    <ReferenceLine y={15} stroke="#10b981" strokeDasharray="3 3" label="Low Vol" />
                    <ReferenceLine y={20} stroke="#3b82f6" strokeDasharray="3 3" label="Normal" />
                    <ReferenceLine y={30} stroke="#f59e0b" strokeDasharray="3 3" label="Elevated" />
                    <Line
                      type="monotone"
                      dataKey="vix"
                      stroke="#8b5cf6"
                      strokeWidth={2}
                      name="VIX"
                      dot={false}
                    />
                    <Line
                      type="monotone"
                      dataKey="vix3m"
                      stroke="#06b6d4"
                      strokeWidth={2}
                      name="VIX3M"
                      dot={false}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            )}
          </>
        )}

        {!regime && !error && (
          <div className="bg-card border border-border rounded-lg p-12 text-center">
            <p className="text-muted-foreground mb-4">No regime data available</p>
            <button
              onClick={calculateRegime}
              disabled={loading}
              className="px-6 py-3 bg-primary text-primary-foreground rounded-lg hover:opacity-90 disabled:opacity-50"
            >
              {loading ? 'Calculating...' : 'Calculate Regime'}
            </button>
          </div>
        )}

        {/* Info */}
        <div className="mt-6 text-sm text-muted-foreground">
          <p className="mb-2">
            <strong>Volatility Regime:</strong> Classification based on VIX level, term structure, and historical context
          </p>
          <p className="mb-2">
            <strong>Term Structure:</strong> Relationship between short-term (VIX) and medium-term (VIX3M) volatility
          </p>
          <p>
            <strong>VRP (Volatility Risk Premium):</strong> Difference between implied volatility (VIX) and realized volatility
          </p>
        </div>
      </div>
    </div>
  )
}
