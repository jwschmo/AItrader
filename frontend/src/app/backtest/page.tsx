'use client'

import { useState } from 'react'

interface TradeResult {
  entry_date: string
  exit_date: string
  entry_price: number
  exit_price: number
  quantity: number
  pnl: number
  pnl_percent: number
  strategy_type: string
  ticker: string
}

interface EquityPoint {
  date: string
  equity: number
  open_positions: number
}

interface Performance {
  total_return: number
  total_return_percent: number
  sharpe_ratio: number
  max_drawdown: number
  max_drawdown_percent: number
  win_rate: number
  profit_factor: number
  total_trades: number
  winning_trades: number
  losing_trades: number
  average_win: number
  average_loss: number
  largest_win: number
  largest_loss: number
  avg_trade_duration_days: number
  initial_capital: number
  final_capital: number
}

interface BacktestResult {
  ticker: string
  strategy_type: string
  start_date: string
  end_date: string
  performance: Performance
  equity_curve: EquityPoint[]
  trades: TradeResult[]
  summary: string
}

export default function BacktestPage() {
  const [result, setResult] = useState<BacktestResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Form state
  const [ticker, setTicker] = useState('SPY')
  const [strategyType, setStrategyType] = useState('iron_condor')
  const [startDate, setStartDate] = useState('2024-01-01')
  const [endDate, setEndDate] = useState('2024-12-31')
  const [initialCapital, setInitialCapital] = useState('100000')
  const [volatility, setVolatility] = useState('0.15')

  const runBacktest = async () => {
    setLoading(true)
    setError(null)

    try {
      const payload = {
        ticker,
        strategy_type: strategyType,
        start_date: startDate,
        end_date: endDate,
        initial_capital: parseFloat(initialCapital),
        average_volatility: parseFloat(volatility),
      }

      const res = await fetch('http://localhost:8007/api/v1/backtest', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })

      if (res.ok) {
        const data = await res.json()
        setResult(data)
      } else {
        const errorData = await res.json()
        setError(errorData.detail || 'Failed to run backtest')
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to run backtest')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen p-8">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-4xl font-bold mb-2">Backtesting</h1>
          <p className="text-muted-foreground">
            Historical strategy simulation and performance analysis
          </p>
        </div>

        {/* Backtest Configuration */}
        <div className="bg-card border border-border rounded-lg p-6 mb-8">
          <h2 className="text-xl font-semibold mb-4">Backtest Parameters</h2>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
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
              <label className="block text-sm font-medium mb-2">Strategy</label>
              <select
                value={strategyType}
                onChange={(e) => setStrategyType(e.target.value)}
                className="w-full px-3 py-2 bg-background border border-border rounded-lg"
              >
                <option value="iron_condor">Iron Condor</option>
                <option value="calendar_spread">Calendar Spread</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium mb-2">Initial Capital</label>
              <input
                type="number"
                value={initialCapital}
                onChange={(e) => setInitialCapital(e.target.value)}
                className="w-full px-3 py-2 bg-background border border-border rounded-lg"
                placeholder="100000"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
            <div>
              <label className="block text-sm font-medium mb-2">Start Date</label>
              <input
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                className="w-full px-3 py-2 bg-background border border-border rounded-lg"
              />
            </div>

            <div>
              <label className="block text-sm font-medium mb-2">End Date</label>
              <input
                type="date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                className="w-full px-3 py-2 bg-background border border-border rounded-lg"
              />
            </div>

            <div>
              <label className="block text-sm font-medium mb-2">Avg Volatility (IV)</label>
              <input
                type="number"
                step="0.01"
                value={volatility}
                onChange={(e) => setVolatility(e.target.value)}
                className="w-full px-3 py-2 bg-background border border-border rounded-lg"
                placeholder="0.15"
              />
            </div>
          </div>

          <button
            onClick={runBacktest}
            disabled={loading}
            className="w-full px-4 py-3 bg-primary text-primary-foreground rounded-lg hover:opacity-90 disabled:opacity-50"
          >
            {loading ? 'Running Backtest...' : 'Run Backtest'}
          </button>
        </div>

        {/* Error Message */}
        {error && (
          <div className="mb-6 p-4 rounded-lg border bg-red-500/10 border-red-500/20 text-red-500">
            {error}
          </div>
        )}

        {/* Results */}
        {result && (
          <>
            {/* Summary */}
            <div className="bg-card border border-border rounded-lg p-6 mb-8">
              <h2 className="text-xl font-semibold mb-4">Summary</h2>
              <p className="text-muted-foreground">{result.summary}</p>
            </div>

            {/* Key Metrics */}
            <div className="grid grid-cols-2 md:grid-cols-5 gap-6 mb-8">
              <div className="bg-card border border-border rounded-lg p-6">
                <div className="text-sm text-muted-foreground mb-1">Total Return</div>
                <div className={`text-2xl font-bold ${
                  result.performance.total_return > 0 ? 'text-green-500' : 'text-red-500'
                }`}>
                  ${result.performance.total_return.toLocaleString()}
                </div>
                <div className="text-xs text-muted-foreground mt-1">
                  {result.performance.total_return_percent.toFixed(2)}%
                </div>
              </div>

              <div className="bg-card border border-border rounded-lg p-6">
                <div className="text-sm text-muted-foreground mb-1">Sharpe Ratio</div>
                <div className="text-2xl font-bold">
                  {result.performance.sharpe_ratio.toFixed(2)}
                </div>
                <div className="text-xs text-muted-foreground mt-1">Risk-adjusted</div>
              </div>

              <div className="bg-card border border-border rounded-lg p-6">
                <div className="text-sm text-muted-foreground mb-1">Max Drawdown</div>
                <div className="text-2xl font-bold text-red-500">
                  {result.performance.max_drawdown_percent.toFixed(2)}%
                </div>
                <div className="text-xs text-muted-foreground mt-1">
                  ${result.performance.max_drawdown.toLocaleString()}
                </div>
              </div>

              <div className="bg-card border border-border rounded-lg p-6">
                <div className="text-sm text-muted-foreground mb-1">Win Rate</div>
                <div className="text-2xl font-bold">
                  {result.performance.win_rate.toFixed(1)}%
                </div>
                <div className="text-xs text-muted-foreground mt-1">
                  {result.performance.winning_trades}/{result.performance.total_trades} trades
                </div>
              </div>

              <div className="bg-card border border-border rounded-lg p-6">
                <div className="text-sm text-muted-foreground mb-1">Profit Factor</div>
                <div className="text-2xl font-bold">
                  {result.performance.profit_factor.toFixed(2)}
                </div>
                <div className="text-xs text-muted-foreground mt-1">Wins/Losses ratio</div>
              </div>
            </div>

            {/* Additional Metrics */}
            <div className="bg-card border border-border rounded-lg p-6 mb-8">
              <h2 className="text-xl font-semibold mb-4">Detailed Statistics</h2>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
                <div>
                  <div className="text-sm text-muted-foreground mb-1">Initial Capital</div>
                  <div className="text-lg font-semibold">
                    ${result.performance.initial_capital.toLocaleString()}
                  </div>
                </div>
                <div>
                  <div className="text-sm text-muted-foreground mb-1">Final Capital</div>
                  <div className="text-lg font-semibold">
                    ${result.performance.final_capital.toLocaleString()}
                  </div>
                </div>
                <div>
                  <div className="text-sm text-muted-foreground mb-1">Average Win</div>
                  <div className="text-lg font-semibold text-green-500">
                    ${result.performance.average_win.toLocaleString()}
                  </div>
                </div>
                <div>
                  <div className="text-sm text-muted-foreground mb-1">Average Loss</div>
                  <div className="text-lg font-semibold text-red-500">
                    ${result.performance.average_loss.toLocaleString()}
                  </div>
                </div>
                <div>
                  <div className="text-sm text-muted-foreground mb-1">Largest Win</div>
                  <div className="text-lg font-semibold text-green-500">
                    ${result.performance.largest_win.toLocaleString()}
                  </div>
                </div>
                <div>
                  <div className="text-sm text-muted-foreground mb-1">Largest Loss</div>
                  <div className="text-lg font-semibold text-red-500">
                    ${result.performance.largest_loss.toLocaleString()}
                  </div>
                </div>
                <div>
                  <div className="text-sm text-muted-foreground mb-1">Avg Hold Period</div>
                  <div className="text-lg font-semibold">
                    {result.performance.avg_trade_duration_days.toFixed(1)} days
                  </div>
                </div>
                <div>
                  <div className="text-sm text-muted-foreground mb-1">Total Trades</div>
                  <div className="text-lg font-semibold">
                    {result.performance.total_trades}
                  </div>
                </div>
              </div>
            </div>

            {/* Equity Curve */}
            <div className="bg-card border border-border rounded-lg p-6 mb-8">
              <h2 className="text-xl font-semibold mb-4">Equity Curve</h2>
              <div className="h-64 flex items-end justify-between gap-1">
                {result.equity_curve.map((point, idx) => {
                  const minEquity = Math.min(...result.equity_curve.map(p => p.equity))
                  const maxEquity = Math.max(...result.equity_curve.map(p => p.equity))
                  const range = maxEquity - minEquity
                  const height = range > 0 ? ((point.equity - minEquity) / range) * 100 : 50

                  return (
                    <div
                      key={idx}
                      className="flex-1 bg-primary rounded-t transition-all hover:opacity-80"
                      style={{ height: `${height}%` }}
                      title={`${point.date}: $${point.equity.toLocaleString()}`}
                    />
                  )
                })}
              </div>
              <div className="flex justify-between mt-4 text-xs text-muted-foreground">
                <span>{result.start_date}</span>
                <span>${result.performance.final_capital.toLocaleString()}</span>
                <span>{result.end_date}</span>
              </div>
            </div>

            {/* Trades Table */}
            <div className="bg-card border border-border rounded-lg p-6">
              <h2 className="text-xl font-semibold mb-4">Trade Log</h2>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-border">
                      <th className="text-left py-3 px-4">Entry Date</th>
                      <th className="text-left py-3 px-4">Exit Date</th>
                      <th className="text-right py-3 px-4">Entry Price</th>
                      <th className="text-right py-3 px-4">Exit Price</th>
                      <th className="text-right py-3 px-4">P&L</th>
                      <th className="text-right py-3 px-4">P&L %</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.trades.map((trade, idx) => (
                      <tr key={idx} className="border-b border-border hover:bg-accent/50">
                        <td className="py-3 px-4">{trade.entry_date.split('T')[0]}</td>
                        <td className="py-3 px-4">{trade.exit_date.split('T')[0]}</td>
                        <td className="text-right py-3 px-4 font-mono">
                          ${trade.entry_price.toFixed(2)}
                        </td>
                        <td className="text-right py-3 px-4 font-mono">
                          ${trade.exit_price.toFixed(2)}
                        </td>
                        <td className={`text-right py-3 px-4 font-mono font-semibold ${
                          trade.pnl > 0 ? 'text-green-500' : 'text-red-500'
                        }`}>
                          ${trade.pnl.toFixed(2)}
                        </td>
                        <td className={`text-right py-3 px-4 font-mono ${
                          trade.pnl_percent > 0 ? 'text-green-500' : 'text-red-500'
                        }`}>
                          {trade.pnl_percent.toFixed(2)}%
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </>
        )}

        {!result && !error && !loading && (
          <div className="bg-card border border-border rounded-lg p-12 text-center">
            <p className="text-muted-foreground mb-4">
              Configure your backtest parameters above and click &quot;Run Backtest&quot; to begin
            </p>
            <p className="text-sm text-muted-foreground">
              Test historical performance of Iron Condor and Calendar Spread strategies
            </p>
          </div>
        )}
      </div>
    </div>
  )
}
