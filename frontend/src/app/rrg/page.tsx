'use client'

import { useEffect, useState } from 'react'
import { ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, ReferenceLine, Cell } from 'recharts'

interface RRGSector {
  ticker: string
  timestamp: string
  benchmark: string
  rs_ratio: number
  rs_momentum: number
  quadrant: string
  ticker_price: number
  benchmark_price: number
  ticker_return_13w: number
  benchmark_return_13w: number
}

interface RRGData {
  timestamp: string
  benchmark: string
  sectors: RRGSector[]
  quadrant_counts: {
    Leading: number
    Improving: number
    Lagging: number
    Weakening: number
  }
  rotation_signal: string
}

const QUADRANT_COLORS = {
  Leading: '#10b981',      // green
  Improving: '#3b82f6',    // blue
  Lagging: '#ef4444',      // red
  Weakening: '#f59e0b',    // amber
}

const SECTOR_NAMES: Record<string, string> = {
  XLK: 'Technology',
  XLF: 'Financials',
  XLV: 'Healthcare',
  XLE: 'Energy',
  XLI: 'Industrials',
  XLY: 'Consumer Discretionary',
  XLP: 'Consumer Staples',
  XLU: 'Utilities',
  XLB: 'Materials',
  XLRE: 'Real Estate',
  XLC: 'Communications',
}

export default function RRGPage() {
  const [data, setData] = useState<RRGData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    fetchRRGData()
    // Refresh every 60 seconds
    const interval = setInterval(fetchRRGData, 60000)
    return () => clearInterval(interval)
  }, [])

  const fetchRRGData = async () => {
    try {
      const response = await fetch('http://localhost:8002/api/v1/rrg/current')
      if (!response.ok) throw new Error('Failed to fetch RRG data')
      const result = await response.json()
      setData(result)
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error')
    } finally {
      setLoading(false)
    }
  }

  const refreshData = async () => {
    setLoading(true)
    try {
      // Trigger calculation
      await fetch('http://localhost:8002/api/v1/rrg/calculate', { method: 'POST' })
      // Fetch updated data
      await fetchRRGData()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to refresh')
    }
  }

  if (loading && !data) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary mx-auto mb-4"></div>
          <p className="text-muted-foreground">Loading RRG data...</p>
        </div>
      </div>
    )
  }

  if (error && !data) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <p className="text-red-500 mb-4">Error: {error}</p>
          <button
            onClick={fetchRRGData}
            className="px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:opacity-90"
          >
            Retry
          </button>
        </div>
      </div>
    )
  }

  if (!data) return null

  const chartData = data.sectors.map(sector => ({
    ...sector,
    x: sector.rs_ratio,
    y: sector.rs_momentum,
    name: sector.ticker,
    fullName: SECTOR_NAMES[sector.ticker] || sector.ticker,
  }))

  return (
    <div className="min-h-screen p-8">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <div className="flex justify-between items-center mb-4">
            <div>
              <h1 className="text-4xl font-bold mb-2">Relative Rotation Graph (RRG)</h1>
              <p className="text-muted-foreground">
                Sector rotation analysis for 11 SPDR sectors vs {data.benchmark}
              </p>
            </div>
            <button
              onClick={refreshData}
              disabled={loading}
              className="px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:opacity-90 disabled:opacity-50"
            >
              {loading ? 'Refreshing...' : 'Recalculate'}
            </button>
          </div>

          {/* Stats Bar */}
          <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-6">
            <div className="bg-card border border-border rounded-lg p-4">
              <div className="text-sm text-muted-foreground mb-1">Signal</div>
              <div className={`text-2xl font-bold ${
                data.rotation_signal === 'bullish' ? 'text-green-500' :
                data.rotation_signal === 'bearish' ? 'text-red-500' :
                'text-yellow-500'
              }`}>
                {data.rotation_signal.toUpperCase()}
              </div>
            </div>
            <div className="bg-card border border-border rounded-lg p-4">
              <div className="text-sm text-muted-foreground mb-1">Leading</div>
              <div className="text-2xl font-bold text-green-500">
                {data.quadrant_counts.Leading}
              </div>
            </div>
            <div className="bg-card border border-border rounded-lg p-4">
              <div className="text-sm text-muted-foreground mb-1">Improving</div>
              <div className="text-2xl font-bold text-blue-500">
                {data.quadrant_counts.Improving}
              </div>
            </div>
            <div className="bg-card border border-border rounded-lg p-4">
              <div className="text-sm text-muted-foreground mb-1">Weakening</div>
              <div className="text-2xl font-bold text-amber-500">
                {data.quadrant_counts.Weakening}
              </div>
            </div>
            <div className="bg-card border border-border rounded-lg p-4">
              <div className="text-sm text-muted-foreground mb-1">Lagging</div>
              <div className="text-2xl font-bold text-red-500">
                {data.quadrant_counts.Lagging}
              </div>
            </div>
          </div>
        </div>

        {/* RRG Chart */}
        <div className="bg-card border border-border rounded-lg p-6 mb-8">
          <h2 className="text-xl font-semibold mb-4">Sector Positioning</h2>
          <ResponsiveContainer width="100%" height={500}>
            <ScatterChart margin={{ top: 20, right: 20, bottom: 20, left: 20 }}>
              <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
              <XAxis
                type="number"
                dataKey="x"
                name="RS-Ratio"
                domain={[90, 110]}
                label={{ value: 'RS-Ratio (Relative Strength)', position: 'bottom' }}
              />
              <YAxis
                type="number"
                dataKey="y"
                name="RS-Momentum"
                domain={[-10, 10]}
                label={{ value: 'RS-Momentum', angle: -90, position: 'left' }}
              />
              <ReferenceLine x={100} stroke="#666" strokeDasharray="3 3" />
              <ReferenceLine y={0} stroke="#666" strokeDasharray="3 3" />
              <Tooltip
                content={({ active, payload }) => {
                  if (active && payload && payload.length) {
                    const data = payload[0].payload
                    return (
                      <div className="bg-background border border-border rounded-lg p-3 shadow-lg">
                        <p className="font-bold mb-1">{data.fullName} ({data.ticker})</p>
                        <p className="text-sm text-muted-foreground mb-2">{data.quadrant}</p>
                        <p className="text-sm">RS-Ratio: {data.rs_ratio.toFixed(2)}</p>
                        <p className="text-sm">RS-Momentum: {data.rs_momentum.toFixed(2)}</p>
                        <p className="text-sm">13w Return: {data.ticker_return_13w.toFixed(2)}%</p>
                      </div>
                    )
                  }
                  return null
                }}
              />
              <Scatter data={chartData} fill="#8884d8">
                {chartData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={QUADRANT_COLORS[entry.quadrant as keyof typeof QUADRANT_COLORS]} />
                ))}
              </Scatter>
            </ScatterChart>
          </ResponsiveContainer>

          {/* Quadrant Labels */}
          <div className="grid grid-cols-2 gap-4 mt-4 text-sm">
            <div className="text-right pr-8 pb-8">
              <span className="px-3 py-1 rounded-full bg-blue-500/20 text-blue-500 font-semibold">
                IMPROVING
              </span>
            </div>
            <div className="pl-8 pb-8">
              <span className="px-3 py-1 rounded-full bg-green-500/20 text-green-500 font-semibold">
                LEADING
              </span>
            </div>
            <div className="text-right pr-8 pt-8">
              <span className="px-3 py-1 rounded-full bg-red-500/20 text-red-500 font-semibold">
                LAGGING
              </span>
            </div>
            <div className="pl-8 pt-8">
              <span className="px-3 py-1 rounded-full bg-amber-500/20 text-amber-500 font-semibold">
                WEAKENING
              </span>
            </div>
          </div>
        </div>

        {/* Sector Details Table */}
        <div className="bg-card border border-border rounded-lg p-6">
          <h2 className="text-xl font-semibold mb-4">Sector Details</h2>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-border">
                  <th className="text-left py-3 px-4">Sector</th>
                  <th className="text-left py-3 px-4">Quadrant</th>
                  <th className="text-right py-3 px-4">RS-Ratio</th>
                  <th className="text-right py-3 px-4">RS-Momentum</th>
                  <th className="text-right py-3 px-4">13w Return</th>
                  <th className="text-right py-3 px-4">Price</th>
                </tr>
              </thead>
              <tbody>
                {data.sectors.map((sector) => (
                  <tr key={sector.ticker} className="border-b border-border hover:bg-accent/50">
                    <td className="py-3 px-4">
                      <div className="font-semibold">{sector.ticker}</div>
                      <div className="text-sm text-muted-foreground">
                        {SECTOR_NAMES[sector.ticker]}
                      </div>
                    </td>
                    <td className="py-3 px-4">
                      <span
                        className="px-3 py-1 rounded-full text-sm font-medium"
                        style={{
                          backgroundColor: `${QUADRANT_COLORS[sector.quadrant as keyof typeof QUADRANT_COLORS]}20`,
                          color: QUADRANT_COLORS[sector.quadrant as keyof typeof QUADRANT_COLORS],
                        }}
                      >
                        {sector.quadrant}
                      </span>
                    </td>
                    <td className="text-right py-3 px-4 font-mono">
                      {sector.rs_ratio.toFixed(2)}
                    </td>
                    <td className="text-right py-3 px-4 font-mono">
                      <span className={sector.rs_momentum >= 0 ? 'text-green-500' : 'text-red-500'}>
                        {sector.rs_momentum >= 0 ? '+' : ''}
                        {sector.rs_momentum.toFixed(2)}
                      </span>
                    </td>
                    <td className="text-right py-3 px-4 font-mono">
                      <span className={sector.ticker_return_13w >= 0 ? 'text-green-500' : 'text-red-500'}>
                        {sector.ticker_return_13w >= 0 ? '+' : ''}
                        {sector.ticker_return_13w.toFixed(2)}%
                      </span>
                    </td>
                    <td className="text-right py-3 px-4 font-mono">
                      ${sector.ticker_price.toFixed(2)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Info Footer */}
        <div className="mt-6 text-sm text-muted-foreground">
          <p>Last updated: {new Date(data.timestamp).toLocaleString()}</p>
          <p className="mt-2">
            The RRG chart shows sector positioning based on relative strength (RS-Ratio) and momentum (RS-Momentum).
            Sectors in the Leading quadrant are outperforming with positive momentum.
          </p>
        </div>
      </div>
    </div>
  )
}
