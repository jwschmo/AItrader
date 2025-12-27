'use client'

import { useState, useEffect } from 'react'

interface AIAgent {
  name: string
  status: 'active' | 'inactive' | 'processing'
  confidence: number
  lastUpdate: string
}

interface TradeSignal {
  symbol: string
  action: 'BUY' | 'SELL' | 'HOLD'
  confidence: number
  rationale: string
  entry_price: number
  target_price: number
  stop_loss: number
  position_size: number
  strategy_type: string
  timestamp: string
  agent: string
}

interface Position {
  symbol: string
  quantity: number
  entry_price: number
  current_price: number
  pnl: number
  pnl_pct: number
}

export default function AITraderPage() {
  const [connected, setConnected] = useState(false)
  const [agents, setAgents] = useState<AIAgent[]>([])
  const [signals, setSignals] = useState<TradeSignal[]>([])
  const [positions] = useState<Position[]>([])
  const [analyzing, setAnalyzing] = useState(false)
  const [symbol, setSymbol] = useState('SPY')
  const [contextExported, setContextExported] = useState(false)

  // Mock data - replace with actual API calls
  const mockAgents: AIAgent[] = [
    { name: 'Market Analysis', status: 'active', confidence: 0.85, lastUpdate: new Date().toISOString() },
    { name: 'Strategy Execution', status: 'active', confidence: 0.78, lastUpdate: new Date().toISOString() },
    { name: 'Risk Management', status: 'active', confidence: 0.92, lastUpdate: new Date().toISOString() },
  ]

  useEffect(() => {
    // Check if OptionsTrader is running
    checkConnection()
    // Fetch agent status
    fetchAgentStatus()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const checkConnection = async () => {
    try {
      // Assuming OptionsTrader runs on port 8000
      const res = await fetch('http://localhost:8000/health').catch(() => null)
      setConnected(res !== null && res.ok)
    } catch {
      setConnected(false)
    }
  }

  const fetchAgentStatus = async () => {
    try {
      const res = await fetch('http://localhost:8000/agents/status')
      if (res.ok) {
        await res.json()
        // Transform data to AIAgent format
        setAgents(mockAgents) // Use mock for now
      }
    } catch {
      // Use mock data if API unavailable
      setAgents(mockAgents)
    }
  }

  const exportContext = async () => {
    setAnalyzing(true)
    try {
      // Gather context from SwingTrader services
      const [macroRes, rrgRes, riskRes] = await Promise.all([
        fetch('http://localhost:8001/api/v1/regime/current'),
        fetch('http://localhost:8002/api/v1/rrg/latest'),
        fetch('http://localhost:8005/api/v1/limits'),
      ])

      // Prepare context for OptionsTrader
      await Promise.all([
        macroRes.ok ? macroRes.json() : null,
        rrgRes.ok ? rrgRes.json() : null,
        riskRes.ok ? riskRes.json() : null,
      ])

      // TODO: Send context to OptionsTrader
      // const context = {
      //   market_regime: macroData,
      //   sectors: rrgData,
      //   risk_limits: riskData,
      //   timestamp: new Date().toISOString(),
      // }
      // await fetch('http://localhost:8000/context/import', {
      //   method: 'POST',
      //   headers: { 'Content-Type': 'application/json' },
      //   body: JSON.stringify(context),
      // })

      setContextExported(true)
      setTimeout(() => setContextExported(false), 3000)
    } catch (error) {
      console.error('Error exporting context:', error)
    } finally {
      setAnalyzing(false)
    }
  }

  const analyzeSymbol = async () => {
    setAnalyzing(true)
    try {
      const res = await fetch('http://localhost:8000/trading/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          symbol,
          position_type: '0DTE',
        }),
      })

      if (res.ok) {
        const decision = await res.json()

        // Add to signals
        const newSignal: TradeSignal = {
          symbol,
          action: decision.action || 'HOLD',
          confidence: decision.confidence || 0,
          rationale: decision.rationale || 'AI analysis complete',
          entry_price: decision.entry_price || 0,
          target_price: decision.target_price || 0,
          stop_loss: decision.stop_loss || 0,
          position_size: decision.position_size || 0,
          strategy_type: decision.strategy_type || '0DTE',
          timestamp: new Date().toISOString(),
          agent: 'Strategy Execution',
        }

        setSignals([newSignal, ...signals])
      }
    } catch (error) {
      console.error('Error analyzing symbol:', error)
      // Add mock signal for demo
      const mockSignal: TradeSignal = {
        symbol,
        action: 'BUY',
        confidence: 0.82,
        rationale: 'Strong bullish momentum with positive RSI divergence. Market regime supports directional trades.',
        entry_price: 450.25,
        target_price: 455.00,
        stop_loss: 448.50,
        position_size: 10,
        strategy_type: '0DTE Call Spread',
        timestamp: new Date().toISOString(),
        agent: 'Strategy Execution',
      }
      setSignals([mockSignal, ...signals])
    } finally {
      setAnalyzing(false)
    }
  }

  const approveSignal = async (signal: TradeSignal) => {
    // TODO: Execute trade via OptionsTrader
    alert(`Signal approved for ${signal.symbol}. In production, this would execute the trade.`)
  }

  const rejectSignal = (index: number) => {
    setSignals(signals.filter((_, i) => i !== index))
  }

  return (
    <div className="min-h-screen p-8 bg-gradient-to-br from-background via-background to-purple-500/5">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h1 className="text-5xl font-bold mb-2 bg-gradient-to-r from-purple-600 to-pink-600 bg-clip-text text-transparent">
                AI Trader
              </h1>
              <p className="text-lg text-muted-foreground">
                AI-powered trade execution with human oversight
              </p>
            </div>
            <div className="flex items-center gap-3">
              <div className={`px-4 py-2 rounded-lg border ${
                connected
                  ? 'bg-green-500/10 border-green-500/20 text-green-600'
                  : 'bg-red-500/10 border-red-500/20 text-red-600'
              }`}>
                <span className="font-semibold text-sm flex items-center gap-2">
                  <span className={`w-2 h-2 rounded-full ${connected ? 'bg-green-500' : 'bg-red-500'} animate-pulse`}></span>
                  {connected ? 'Connected' : 'Disconnected'}
                </span>
              </div>
            </div>
          </div>
        </div>

        {/* Connection Warning */}
        {!connected && (
          <div className="mb-8 p-6 bg-orange-500/10 border border-orange-500/20 rounded-lg">
            <div className="flex items-start gap-4">
              <div className="text-3xl">⚠️</div>
              <div>
                <div className="font-semibold text-orange-600 mb-2">OptionsTrader Not Connected</div>
                <p className="text-sm text-muted-foreground mb-3">
                  The OptionsTrader AI system is not currently running. Start it to enable live trading features.
                </p>
                <code className="text-xs bg-background px-3 py-1 rounded">
                  cd ../optionsTrader && python -m backend.api.main
                </code>
              </div>
            </div>
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
          {/* AI Agents Status */}
          <div className="lg:col-span-3">
            <div className="bg-card border border-border rounded-lg p-6 shadow-lg">
              <h2 className="text-2xl font-semibold mb-4 flex items-center gap-2">
                <span>🤖</span> AI Agents Status
              </h2>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {agents.map((agent, idx) => (
                  <div
                    key={idx}
                    className="bg-gradient-to-br from-purple-500/10 to-pink-500/10 border border-purple-500/20 rounded-lg p-4"
                  >
                    <div className="flex items-center justify-between mb-3">
                      <div className="font-semibold">{agent.name}</div>
                      <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                        agent.status === 'active'
                          ? 'bg-green-500 text-white'
                          : agent.status === 'processing'
                          ? 'bg-blue-500 text-white'
                          : 'bg-gray-500 text-white'
                      }`}>
                        {agent.status}
                      </span>
                    </div>
                    <div className="space-y-2">
                      <div className="flex items-center justify-between text-sm">
                        <span className="text-muted-foreground">Confidence:</span>
                        <span className="font-medium">{(agent.confidence * 100).toFixed(0)}%</span>
                      </div>
                      <div className="w-full h-2 bg-accent rounded-full overflow-hidden">
                        <div
                          className="h-full bg-gradient-to-r from-purple-500 to-pink-500"
                          style={{ width: `${agent.confidence * 100}%` }}
                        />
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Context Export */}
          <div className="lg:col-span-3">
            <div className="bg-card border border-border rounded-lg p-6 shadow-lg">
              <h2 className="text-2xl font-semibold mb-4 flex items-center gap-2">
                <span>📤</span> Export SwingTrader Context
              </h2>
              <p className="text-sm text-muted-foreground mb-4">
                Export market analysis, sector rotation, and risk parameters to AI agents for informed decision-making.
              </p>
              <button
                onClick={exportContext}
                disabled={!connected || analyzing}
                className="px-6 py-3 bg-gradient-to-r from-blue-600 to-purple-600 text-white rounded-lg hover:from-blue-700 hover:to-purple-700 transition-all disabled:opacity-50 disabled:cursor-not-allowed font-semibold shadow-lg"
              >
                {contextExported ? '✓ Context Exported' : analyzing ? 'Exporting...' : 'Export Context to AI'}
              </button>
            </div>
          </div>

          {/* Trade Analysis */}
          <div className="lg:col-span-3">
            <div className="bg-card border border-border rounded-lg p-6 shadow-lg">
              <h2 className="text-2xl font-semibold mb-4 flex items-center gap-2">
                <span>🔍</span> AI Trade Analysis
              </h2>
              <div className="flex gap-4 mb-4">
                <input
                  type="text"
                  value={symbol}
                  onChange={(e) => setSymbol(e.target.value.toUpperCase())}
                  placeholder="Enter symbol (e.g., SPY)"
                  className="flex-1 px-4 py-3 bg-background border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
                />
                <button
                  onClick={analyzeSymbol}
                  disabled={!symbol || analyzing}
                  className="px-8 py-3 bg-gradient-to-r from-purple-600 to-pink-600 text-white rounded-lg hover:from-purple-700 hover:to-pink-700 transition-all disabled:opacity-50 disabled:cursor-not-allowed font-semibold shadow-lg"
                >
                  {analyzing ? '⟳ Analyzing...' : 'Analyze'}
                </button>
              </div>
              <p className="text-xs text-muted-foreground">
                AI agents will analyze the symbol using market context, technical indicators, and risk parameters.
              </p>
            </div>
          </div>

          {/* Trade Signals */}
          <div className="lg:col-span-3">
            <div className="bg-card border border-border rounded-lg p-6 shadow-lg">
              <h2 className="text-2xl font-semibold mb-4 flex items-center gap-2">
                <span>📊</span> AI Trade Signals
              </h2>

              {signals.length === 0 ? (
                <div className="text-center py-12 text-muted-foreground">
                  <div className="text-5xl mb-4">📭</div>
                  <p>No trade signals yet. Analyze a symbol to get AI-powered recommendations.</p>
                </div>
              ) : (
                <div className="space-y-4">
                  {signals.map((signal, idx) => (
                    <div
                      key={idx}
                      className="bg-gradient-to-br from-purple-500/5 to-pink-500/5 border border-purple-500/20 rounded-lg p-6"
                    >
                      <div className="flex items-start justify-between mb-4">
                        <div>
                          <div className="flex items-center gap-3 mb-2">
                            <span className="text-2xl font-bold">{signal.symbol}</span>
                            <span className={`px-3 py-1 rounded-full text-sm font-semibold ${
                              signal.action === 'BUY'
                                ? 'bg-green-500 text-white'
                                : signal.action === 'SELL'
                                ? 'bg-red-500 text-white'
                                : 'bg-gray-500 text-white'
                            }`}>
                              {signal.action}
                            </span>
                            <span className="px-3 py-1 bg-purple-500/20 text-purple-600 rounded-full text-sm font-medium">
                              {(signal.confidence * 100).toFixed(0)}% Confidence
                            </span>
                          </div>
                          <div className="text-sm text-muted-foreground">{signal.strategy_type}</div>
                        </div>
                        <div className="text-right">
                          <div className="text-xs text-muted-foreground mb-1">Generated by</div>
                          <div className="text-sm font-medium">{signal.agent}</div>
                        </div>
                      </div>

                      <div className="bg-background/50 rounded-lg p-4 mb-4">
                        <div className="text-sm font-semibold mb-2 text-purple-600">Rationale:</div>
                        <p className="text-sm text-muted-foreground">{signal.rationale}</p>
                      </div>

                      <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-4">
                        <div>
                          <div className="text-xs text-muted-foreground mb-1">Entry Price</div>
                          <div className="font-semibold">${signal.entry_price.toFixed(2)}</div>
                        </div>
                        <div>
                          <div className="text-xs text-muted-foreground mb-1">Target Price</div>
                          <div className="font-semibold text-green-600">${signal.target_price.toFixed(2)}</div>
                        </div>
                        <div>
                          <div className="text-xs text-muted-foreground mb-1">Stop Loss</div>
                          <div className="font-semibold text-red-600">${signal.stop_loss.toFixed(2)}</div>
                        </div>
                        <div>
                          <div className="text-xs text-muted-foreground mb-1">Position Size</div>
                          <div className="font-semibold">{signal.position_size} contracts</div>
                        </div>
                        <div>
                          <div className="text-xs text-muted-foreground mb-1">Risk/Reward</div>
                          <div className="font-semibold">
                            {((signal.target_price - signal.entry_price) / (signal.entry_price - signal.stop_loss)).toFixed(2)}
                          </div>
                        </div>
                      </div>

                      <div className="flex gap-3">
                        <button
                          onClick={() => approveSignal(signal)}
                          className="flex-1 px-4 py-3 bg-gradient-to-r from-green-600 to-emerald-600 text-white rounded-lg hover:from-green-700 hover:to-emerald-700 transition-all font-semibold shadow-lg"
                        >
                          ✓ Approve & Execute
                        </button>
                        <button
                          onClick={() => rejectSignal(idx)}
                          className="flex-1 px-4 py-3 bg-gradient-to-r from-red-600 to-rose-600 text-white rounded-lg hover:from-red-700 hover:to-rose-700 transition-all font-semibold shadow-lg"
                        >
                          ✗ Reject
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Active Positions */}
          <div className="lg:col-span-3">
            <div className="bg-card border border-border rounded-lg p-6 shadow-lg">
              <h2 className="text-2xl font-semibold mb-4 flex items-center gap-2">
                <span>💼</span> Active Positions
              </h2>

              {positions.length === 0 ? (
                <div className="text-center py-8 text-muted-foreground">
                  <div className="text-4xl mb-2">📊</div>
                  <p>No active positions. Approved signals will appear here.</p>
                </div>
              ) : (
                <div className="space-y-3">
                  {positions.map((position, idx) => (
                    <div
                      key={idx}
                      className="flex items-center justify-between p-4 bg-gradient-to-r from-purple-500/5 to-pink-500/5 border border-purple-500/20 rounded-lg"
                    >
                      <div>
                        <div className="font-semibold text-lg">{position.symbol}</div>
                        <div className="text-sm text-muted-foreground">
                          {position.quantity} @ ${position.entry_price.toFixed(2)}
                        </div>
                      </div>
                      <div className="text-right">
                        <div className="font-semibold">${position.current_price.toFixed(2)}</div>
                        <div className={`text-sm font-medium ${position.pnl >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                          {position.pnl >= 0 ? '+' : ''}{position.pnl_pct.toFixed(2)}%
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Integration Info */}
        <div className="mt-8 bg-gradient-to-r from-blue-500/10 via-purple-500/10 to-pink-500/10 border border-blue-500/20 rounded-lg p-6">
          <h3 className="text-lg font-semibold mb-2 flex items-center gap-2">
            <span>💡</span> How AI Trading Works
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm text-muted-foreground">
            <div>
              <div className="font-semibold text-purple-600 mb-1">1. Export Context</div>
              <p>Market regime, sector analysis, and risk limits from SwingTrader feed AI decision-making.</p>
            </div>
            <div>
              <div className="font-semibold text-purple-600 mb-1">2. AI Analysis</div>
              <p>Multi-agent system analyzes symbols using market context, technicals, and sentiment.</p>
            </div>
            <div>
              <div className="font-semibold text-purple-600 mb-1">3. Human Approval</div>
              <p>Review AI signals with confidence scores before executing via Interactive Brokers.</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
