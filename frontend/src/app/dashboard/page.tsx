'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'

interface RegimeData {
  regime: string
  vix_level: number
  bias: string
  timestamp: string
}

interface SectorData {
  ticker: string
  rs_ratio: number
  rs_momentum: number
  quadrant: string
}

interface ServiceStatus {
  name: string
  port: number
  status: 'online' | 'offline'
  url: string
}

export default function DashboardPage() {
  const [regime, setRegime] = useState<RegimeData | null>(null)
  const [sectors, setSectors] = useState<SectorData[]>([])
  const [services, setServices] = useState<ServiceStatus[]>([
    { name: 'Macro Engine', port: 8001, status: 'offline', url: '/macro' },
    { name: 'RRG Service', port: 8002, status: 'offline', url: '/rrg' },
    { name: 'Data Ingestion', port: 8003, status: 'offline', url: '/admin' },
    { name: 'Trade Constructor', port: 8004, status: 'offline', url: '/trades' },
    { name: 'Risk Engine', port: 8005, status: 'offline', url: '/risk' },
    { name: 'Vol Surface', port: 8006, status: 'offline', url: '/volsurface' },
    { name: 'Backtesting', port: 8007, status: 'offline', url: '/backtest' },
  ])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchDashboardData()
    const interval = setInterval(fetchDashboardData, 30000) // Refresh every 30s
    return () => clearInterval(interval)
  }, [])

  const fetchDashboardData = async () => {
    setLoading(true)

    // Check service health
    const serviceChecks = services.map(async (service) => {
      try {
        const res = await fetch(`http://localhost:${service.port}/health`, {
          signal: AbortSignal.timeout(3000),
        })
        return { ...service, status: res.ok ? 'online' : 'offline' }
      } catch {
        return { ...service, status: 'offline' }
      }
    })

    const updatedServices = await Promise.all(serviceChecks)
    setServices(updatedServices as ServiceStatus[])

    // Fetch regime data
    try {
      const regimeRes = await fetch('http://localhost:8001/api/v1/regime/current')
      if (regimeRes.ok) {
        const regimeData = await regimeRes.json()
        setRegime(regimeData)
      }
    } catch (err) {
      console.error('Failed to fetch regime:', err)
    }

    // Fetch top sectors from RRG
    try {
      const rrgsRes = await fetch('http://localhost:8002/api/v1/rrg/current')
      if (rrgsRes.ok) {
        const rrgsData = await rrgsRes.json()
        // Extract sectors array from the response
        if (rrgsData.sectors) {
          setSectors(rrgsData.sectors.slice(0, 5))
        }
      }
    } catch (err) {
      console.error('Failed to fetch sectors:', err)
    }

    setLoading(false)
  }

  const onlineServices = services.filter((s) => s.status === 'online').length

  return (
    <div className="min-h-screen p-8">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-4xl font-bold mb-2">HedgeFundFlow Dashboard</h1>
          <p className="text-muted-foreground">
            Real-time market analysis and portfolio management
          </p>
        </div>

        {/* System Status Banner */}
        <div className={`border rounded-lg p-6 mb-8 ${
          onlineServices === services.length
            ? 'bg-green-500/10 border-green-500/20'
            : onlineServices > services.length / 2
            ? 'bg-yellow-500/10 border-yellow-500/20'
            : 'bg-red-500/10 border-red-500/20'
        }`}>
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-xl font-semibold mb-1">System Status</h2>
              <p className="text-muted-foreground">
                {onlineServices} of {services.length} services online
              </p>
            </div>
            <div className="text-3xl font-bold">
              {Math.round((onlineServices / services.length) * 100)}%
            </div>
          </div>
        </div>

        {/* Service Status Grid */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
          {services.map((service) => (
            <Link
              key={service.port}
              href={service.url}
              className="bg-card border border-border rounded-lg p-6 hover:border-primary transition-colors"
            >
              <div className="flex items-center justify-between mb-3">
                <h3 className="font-semibold">{service.name}</h3>
                <span className={`w-3 h-3 rounded-full ${
                  service.status === 'online' ? 'bg-green-500' : 'bg-red-500'
                }`} />
              </div>
              <div className="text-sm text-muted-foreground">
                Port {service.port}
              </div>
              <div className="text-xs text-muted-foreground mt-1">
                {service.status === 'online' ? 'Operational' : 'Offline'}
              </div>
            </Link>
          ))}
        </div>

        {/* Market Overview */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-8 mb-8">
          {/* Volatility Regime */}
          <div className="bg-card border border-border rounded-lg p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-xl font-semibold">Market Regime</h2>
              <Link
                href="/macro"
                className="text-sm text-primary hover:underline"
              >
                View Details →
              </Link>
            </div>

            {regime ? (
              <>
                <div className="space-y-4">
                  <div>
                    <div className="text-sm text-muted-foreground mb-1">
                      Volatility Regime
                    </div>
                    <div className={`text-2xl font-bold ${
                      regime.regime === 'Low Vol'
                        ? 'text-green-500'
                        : regime.regime === 'Normal'
                        ? 'text-blue-500'
                        : regime.regime === 'High Vol'
                        ? 'text-yellow-500'
                        : 'text-red-500'
                    }`}>
                      {regime.regime}
                    </div>
                  </div>

                  <div>
                    <div className="text-sm text-muted-foreground mb-1">VIX Level</div>
                    <div className="text-2xl font-bold">
                      {regime.vix_level?.toFixed(2) || 'N/A'}
                    </div>
                  </div>

                  <div>
                    <div className="text-sm text-muted-foreground mb-1">
                      Market Bias
                    </div>
                    <div className="text-xl font-semibold capitalize">
                      {regime.bias}
                    </div>
                  </div>
                </div>

                <div className="mt-4 pt-4 border-t border-border">
                  <div className="text-xs text-muted-foreground">
                    Last updated: {new Date(regime.timestamp).toLocaleString()}
                  </div>
                </div>
              </>
            ) : (
              <div className="text-center py-8 text-muted-foreground">
                {loading ? 'Loading...' : 'No regime data available'}
              </div>
            )}
          </div>

          {/* Top Sectors */}
          <div className="bg-card border border-border rounded-lg p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-xl font-semibold">Top Sectors</h2>
              <Link
                href="/rrg"
                className="text-sm text-primary hover:underline"
              >
                View RRG →
              </Link>
            </div>

            {sectors.length > 0 ? (
              <div className="space-y-3">
                {sectors.map((sector, idx) => (
                  <div
                    key={sector.ticker}
                    className="flex items-center justify-between p-3 bg-background rounded-lg"
                  >
                    <div className="flex items-center gap-3">
                      <div className="text-2xl font-bold text-muted-foreground">
                        #{idx + 1}
                      </div>
                      <div>
                        <div className="font-medium">{sector.ticker}</div>
                        <div className="text-sm text-muted-foreground">
                          RS: {sector.rs_ratio?.toFixed(3) || 'N/A'}
                        </div>
                      </div>
                    </div>
                    <div className={`text-lg font-semibold ${
                      (sector.rs_momentum || 0) > 0 ? 'text-green-500' : 'text-red-500'
                    }`}>
                      {(sector.rs_momentum || 0) > 0 ? '+' : ''}{sector.rs_momentum?.toFixed(3) || '0.000'}
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-8 text-muted-foreground">
                {loading ? 'Loading...' : 'No sector data available'}
              </div>
            )}
          </div>
        </div>

        {/* Quick Actions */}
        <div className="bg-card border border-border rounded-lg p-6">
          <h2 className="text-xl font-semibold mb-4">Quick Actions</h2>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <Link
              href="/trades"
              className="p-4 bg-primary/10 border border-primary/20 rounded-lg hover:bg-primary/20 transition-colors text-center"
            >
              <div className="text-2xl mb-2">📊</div>
              <div className="font-semibold">Generate Strategy</div>
              <div className="text-xs text-muted-foreground mt-1">
                Build options strategies
              </div>
            </Link>

            <Link
              href="/risk"
              className="p-4 bg-primary/10 border border-primary/20 rounded-lg hover:bg-primary/20 transition-colors text-center"
            >
              <div className="text-2xl mb-2">⚠️</div>
              <div className="font-semibold">Check Risk</div>
              <div className="text-xs text-muted-foreground mt-1">
                Calculate portfolio VaR
              </div>
            </Link>

            <Link
              href="/macro"
              className="p-4 bg-primary/10 border border-primary/20 rounded-lg hover:bg-primary/20 transition-colors text-center"
            >
              <div className="text-2xl mb-2">📈</div>
              <div className="font-semibold">Market Regime</div>
              <div className="text-xs text-muted-foreground mt-1">
                View volatility analysis
              </div>
            </Link>

            <Link
              href="/admin"
              className="p-4 bg-primary/10 border border-primary/20 rounded-lg hover:bg-primary/20 transition-colors text-center"
            >
              <div className="text-2xl mb-2">🔧</div>
              <div className="font-semibold">Manage Data</div>
              <div className="text-xs text-muted-foreground mt-1">
                Data ingestion control
              </div>
            </Link>
          </div>
        </div>

        {/* Trading Workflow */}
        <div className="mt-8 bg-card border border-border rounded-lg p-6">
          <h2 className="text-xl font-semibold mb-4">Suggested Trading Workflow</h2>
          <div className="flex flex-col md:flex-row items-center justify-between gap-4">
            <div className="flex-1 text-center p-4 bg-background rounded-lg">
              <div className="text-3xl mb-2">1️⃣</div>
              <div className="font-semibold mb-1">Check Regime</div>
              <div className="text-sm text-muted-foreground">
                Understand market conditions
              </div>
              <Link href="/macro" className="text-xs text-primary hover:underline mt-2 block">
                Go to Macro →
              </Link>
            </div>

            <div className="text-2xl text-muted-foreground">→</div>

            <div className="flex-1 text-center p-4 bg-background rounded-lg">
              <div className="text-3xl mb-2">2️⃣</div>
              <div className="font-semibold mb-1">Identify Sectors</div>
              <div className="text-sm text-muted-foreground">
                Find leading opportunities
              </div>
              <Link href="/rrg" className="text-xs text-primary hover:underline mt-2 block">
                Go to RRG →
              </Link>
            </div>

            <div className="text-2xl text-muted-foreground">→</div>

            <div className="flex-1 text-center p-4 bg-background rounded-lg">
              <div className="text-3xl mb-2">3️⃣</div>
              <div className="font-semibold mb-1">Build Strategy</div>
              <div className="text-sm text-muted-foreground">
                Generate options trades
              </div>
              <Link href="/trades" className="text-xs text-primary hover:underline mt-2 block">
                Go to Trades →
              </Link>
            </div>

            <div className="text-2xl text-muted-foreground">→</div>

            <div className="flex-1 text-center p-4 bg-background rounded-lg">
              <div className="text-3xl mb-2">4️⃣</div>
              <div className="font-semibold mb-1">Calculate Risk</div>
              <div className="text-sm text-muted-foreground">
                Verify compliance
              </div>
              <Link href="/risk" className="text-xs text-primary hover:underline mt-2 block">
                Go to Risk →
              </Link>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
