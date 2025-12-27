'use client'

import { useEffect, useState } from 'react'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts'

interface IVRankData {
  ticker: string
  timestamp: string
  current_iv: number
  iv_rank: number
  vol_signal: string
  confidence: number
  hv_20d: number | null
  iv_hv_diff: number | null
  put_call_skew: number | null
  recommended_strategy: string
}

interface SignalsResponse {
  count: number
  candidates: IVRankData[]
  signal: string
}

const SIGNAL_COLORS = {
  sell_premium: '#10b981',    // green
  buy_premium: '#3b82f6',     // blue
  neutral: '#6b7280',         // gray
}

const SIGNAL_LABELS = {
  sell_premium: 'Sell Premium',
  buy_premium: 'Buy Premium',
  neutral: 'Neutral',
}

export default function VolSurfacePage() {
  const [sellPremium, setSellPremium] = useState<SignalsResponse | null>(null)
  const [buyPremium, setBuyPremium] = useState<SignalsResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [calculating, setCalculating] = useState(false)

  useEffect(() => {
    fetchData()
    // Refresh every 60 seconds
    const interval = setInterval(fetchData, 60000)
    return () => clearInterval(interval)
  }, [])

  const fetchData = async () => {
    try {
      const [sellRes, buyRes] = await Promise.all([
        fetch('http://localhost:8006/api/v1/signals/sell-premium'),
        fetch('http://localhost:8006/api/v1/signals/buy-premium'),
      ])

      if (!sellRes.ok || !buyRes.ok) throw new Error('Failed to fetch volatility data')

      const sellData = await sellRes.json()
      const buyData = await buyRes.json()

      setSellPremium(sellData)
      setBuyPremium(buyData)
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error')
    } finally {
      setLoading(false)
    }
  }

  const calculateIVRank = async () => {
    setCalculating(true)
    try {
      // Calculate for common tickers (sectors + SPY)
      const tickers = ['SPY', 'XLK', 'XLF', 'XLV', 'XLE', 'XLI', 'XLY', 'XLP', 'XLU', 'XLB', 'XLRE', 'XLC']

      await fetch('http://localhost:8006/api/v1/calculate-iv-rank', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tickers }),
      })

      // Refresh data after calculation
      await fetchData()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Calculation failed')
    } finally {
      setCalculating(false)
    }
  }

  if (loading && !sellPremium) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary mx-auto mb-4"></div>
          <p className="text-muted-foreground">Loading volatility data...</p>
        </div>
      </div>
    )
  }

  const allCandidates = [
    ...(sellPremium?.candidates || []),
    ...(buyPremium?.candidates || []),
  ]

  const hasData = allCandidates.length > 0

  // Prepare chart data
  const chartData = allCandidates.map(c => ({
    ticker: c.ticker,
    ivRank: c.iv_rank,
    signal: c.vol_signal,
  }))

  return (
    <div className="min-h-screen p-8">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <div className="flex justify-between items-center mb-4">
            <div>
              <h1 className="text-4xl font-bold mb-2">Volatility Surface</h1>
              <p className="text-muted-foreground">
                IV Rank analysis and options premium trading signals
              </p>
            </div>
            <button
              onClick={calculateIVRank}
              disabled={calculating}
              className="px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:opacity-90 disabled:opacity-50"
            >
              {calculating ? 'Calculating...' : 'Calculate IV Rank'}
            </button>
          </div>

          {error && (
            <div className="bg-red-500/10 border border-red-500/20 rounded-lg p-4 mb-4">
              <p className="text-red-500">Error: {error}</p>
            </div>
          )}

          {/* Stats Bar */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
            <div className="bg-card border border-border rounded-lg p-4">
              <div className="text-sm text-muted-foreground mb-1">Total Analyzed</div>
              <div className="text-2xl font-bold">
                {allCandidates.length}
              </div>
            </div>
            <div className="bg-card border border-border rounded-lg p-4">
              <div className="text-sm text-muted-foreground mb-1">Sell Premium (High IV)</div>
              <div className="text-2xl font-bold text-green-500">
                {sellPremium?.count || 0}
              </div>
            </div>
            <div className="bg-card border border-border rounded-lg p-4">
              <div className="text-sm text-muted-foreground mb-1">Buy Premium (Low IV)</div>
              <div className="text-2xl font-bold text-blue-500">
                {buyPremium?.count || 0}
              </div>
            </div>
          </div>
        </div>

        {!hasData ? (
          /* Empty State */
          <div className="bg-card border border-border rounded-lg p-12 text-center">
            <div className="max-w-md mx-auto">
              <div className="text-6xl mb-4">📈</div>
              <h2 className="text-2xl font-bold mb-2">No Volatility Data Yet</h2>
              <p className="text-muted-foreground mb-6">
                Calculate IV Rank for tickers to see options trading signals and volatility analysis.
              </p>
              <button
                onClick={calculateIVRank}
                disabled={calculating}
                className="px-6 py-3 bg-primary text-primary-foreground rounded-lg hover:opacity-90 disabled:opacity-50"
              >
                {calculating ? 'Calculating...' : 'Calculate IV Rank for Sectors'}
              </button>
              <p className="text-sm text-muted-foreground mt-4">
                This will analyze SPY and 11 sector ETFs for IV Rank, skew, and premium trading opportunities.
              </p>
            </div>
          </div>
        ) : (
          <>
            {/* IV Rank Distribution Chart */}
            <div className="bg-card border border-border rounded-lg p-6 mb-8">
              <h2 className="text-xl font-semibold mb-4">IV Rank Distribution</h2>
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
                  <XAxis dataKey="ticker" />
                  <YAxis domain={[0, 100]} label={{ value: 'IV Rank (%)', angle: -90, position: 'left' }} />
                  <Tooltip
                    content={({ active, payload }) => {
                      if (active && payload && payload.length) {
                        const data = payload[0].payload
                        return (
                          <div className="bg-background border border-border rounded-lg p-3 shadow-lg">
                            <p className="font-bold mb-1">{data.ticker}</p>
                            <p className="text-sm">IV Rank: {data.ivRank.toFixed(1)}%</p>
                            <p className="text-sm capitalize">Signal: {SIGNAL_LABELS[data.signal as keyof typeof SIGNAL_LABELS]}</p>
                          </div>
                        )
                      }
                      return null
                    }}
                  />
                  <Bar dataKey="ivRank" name="IV Rank">
                    {chartData.map((entry, index) => (
                      <Cell
                        key={`cell-${index}`}
                        fill={SIGNAL_COLORS[entry.signal as keyof typeof SIGNAL_COLORS]}
                      />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
              <div className="flex justify-center gap-4 mt-4 text-sm">
                <div className="flex items-center gap-2">
                  <div className="w-4 h-4 rounded bg-green-500"></div>
                  <span>Sell Premium (High IV)</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-4 h-4 rounded bg-blue-500"></div>
                  <span>Buy Premium (Low IV)</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-4 h-4 rounded bg-gray-500"></div>
                  <span>Neutral</span>
                </div>
              </div>
            </div>

            {/* Signal Cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
              {/* Sell Premium Candidates */}
              <div className="bg-card border border-border rounded-lg p-6">
                <div className="flex items-center gap-2 mb-4">
                  <div className="text-2xl">💰</div>
                  <h2 className="text-xl font-semibold">Sell Premium Opportunities</h2>
                </div>
                {sellPremium && sellPremium.count > 0 ? (
                  <div className="space-y-3">
                    {sellPremium.candidates.map((candidate) => (
                      <div key={candidate.ticker} className="border border-border rounded-lg p-4 hover:bg-accent/50">
                        <div className="flex justify-between items-start mb-2">
                          <div>
                            <div className="font-bold text-lg">{candidate.ticker}</div>
                            <div className="text-sm text-muted-foreground">{candidate.recommended_strategy}</div>
                          </div>
                          <div className="text-right">
                            <div className="text-2xl font-bold text-green-500">{candidate.iv_rank.toFixed(0)}%</div>
                            <div className="text-xs text-muted-foreground">IV Rank</div>
                          </div>
                        </div>
                        <div className="grid grid-cols-2 gap-2 text-sm">
                          <div>
                            <span className="text-muted-foreground">Current IV:</span>{' '}
                            <span className="font-mono">{candidate.current_iv.toFixed(1)}%</span>
                          </div>
                          <div>
                            <span className="text-muted-foreground">Confidence:</span>{' '}
                            <span className="font-mono">{(candidate.confidence * 100).toFixed(0)}%</span>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-muted-foreground text-center py-8">No high IV opportunities at the moment</p>
                )}
              </div>

              {/* Buy Premium Candidates */}
              <div className="bg-card border border-border rounded-lg p-6">
                <div className="flex items-center gap-2 mb-4">
                  <div className="text-2xl">📊</div>
                  <h2 className="text-xl font-semibold">Buy Premium Opportunities</h2>
                </div>
                {buyPremium && buyPremium.count > 0 ? (
                  <div className="space-y-3">
                    {buyPremium.candidates.map((candidate) => (
                      <div key={candidate.ticker} className="border border-border rounded-lg p-4 hover:bg-accent/50">
                        <div className="flex justify-between items-start mb-2">
                          <div>
                            <div className="font-bold text-lg">{candidate.ticker}</div>
                            <div className="text-sm text-muted-foreground">{candidate.recommended_strategy}</div>
                          </div>
                          <div className="text-right">
                            <div className="text-2xl font-bold text-blue-500">{candidate.iv_rank.toFixed(0)}%</div>
                            <div className="text-xs text-muted-foreground">IV Rank</div>
                          </div>
                        </div>
                        <div className="grid grid-cols-2 gap-2 text-sm">
                          <div>
                            <span className="text-muted-foreground">Current IV:</span>{' '}
                            <span className="font-mono">{candidate.current_iv.toFixed(1)}%</span>
                          </div>
                          <div>
                            <span className="text-muted-foreground">Confidence:</span>{' '}
                            <span className="font-mono">{(candidate.confidence * 100).toFixed(0)}%</span>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-muted-foreground text-center py-8">No low IV opportunities at the moment</p>
                )}
              </div>
            </div>

            {/* Detailed Table */}
            <div className="bg-card border border-border rounded-lg p-6">
              <h2 className="text-xl font-semibold mb-4">All Tickers</h2>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-border">
                      <th className="text-left py-3 px-4">Ticker</th>
                      <th className="text-left py-3 px-4">Signal</th>
                      <th className="text-right py-3 px-4">IV Rank</th>
                      <th className="text-right py-3 px-4">Current IV</th>
                      <th className="text-right py-3 px-4">HV (20d)</th>
                      <th className="text-right py-3 px-4">IV-HV</th>
                      <th className="text-right py-3 px-4">Confidence</th>
                      <th className="text-left py-3 px-4">Strategy</th>
                    </tr>
                  </thead>
                  <tbody>
                    {allCandidates.map((candidate) => (
                      <tr key={candidate.ticker} className="border-b border-border hover:bg-accent/50">
                        <td className="py-3 px-4 font-semibold">{candidate.ticker}</td>
                        <td className="py-3 px-4">
                          <span
                            className="px-3 py-1 rounded-full text-sm font-medium capitalize"
                            style={{
                              backgroundColor: `${SIGNAL_COLORS[candidate.vol_signal as keyof typeof SIGNAL_COLORS]}20`,
                              color: SIGNAL_COLORS[candidate.vol_signal as keyof typeof SIGNAL_COLORS],
                            }}
                          >
                            {SIGNAL_LABELS[candidate.vol_signal as keyof typeof SIGNAL_LABELS]}
                          </span>
                        </td>
                        <td className="text-right py-3 px-4 font-mono font-bold">
                          {candidate.iv_rank.toFixed(1)}%
                        </td>
                        <td className="text-right py-3 px-4 font-mono">
                          {candidate.current_iv.toFixed(1)}%
                        </td>
                        <td className="text-right py-3 px-4 font-mono">
                          {candidate.hv_20d !== null ? `${candidate.hv_20d.toFixed(1)}%` : 'N/A'}
                        </td>
                        <td className="text-right py-3 px-4 font-mono">
                          {candidate.iv_hv_diff !== null ? (
                            <span className={candidate.iv_hv_diff >= 0 ? 'text-green-500' : 'text-red-500'}>
                              {candidate.iv_hv_diff >= 0 ? '+' : ''}
                              {candidate.iv_hv_diff.toFixed(1)}%
                            </span>
                          ) : (
                            'N/A'
                          )}
                        </td>
                        <td className="text-right py-3 px-4 font-mono">
                          {(candidate.confidence * 100).toFixed(0)}%
                        </td>
                        <td className="py-3 px-4 text-sm text-muted-foreground">
                          {candidate.recommended_strategy}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </>
        )}

        {/* Info Footer */}
        <div className="mt-6 text-sm text-muted-foreground">
          <p className="mb-2">
            <strong>IV Rank:</strong> Shows where current IV sits relative to its 52-week range (0-100%).
            High IV Rank (&gt;70%) suggests selling premium. Low IV Rank (&lt;30%) suggests buying premium.
          </p>
          <p>
            <strong>IV-HV Difference:</strong> Positive values indicate IV is higher than realized volatility,
            which may favor selling strategies.
          </p>
        </div>
      </div>
    </div>
  )
}
