'use client'

import { useEffect, useState } from 'react'

interface IngestJob {
  job_id: string
  status: string
  records_fetched?: number
  records_inserted?: number
  duration_seconds?: number
  message: string
}

interface VIXData {
  vix: number
  vvix: number
  vix9d: number
  vix3m: number
  vix6m: number
  spy_close: number
  spy_realized_vol: number
  term_structure: string
  vrp: number
}

const SECTOR_TICKERS = ['SPY', 'XLK', 'XLF', 'XLV', 'XLE', 'XLI', 'XLY', 'XLP', 'XLU', 'XLB', 'XLRE', 'XLC']

export default function AdminPage() {
  const [jobs, setJobs] = useState<IngestJob[]>([])
  const [vixData, setVixData] = useState<VIXData | null>(null)
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState<{ type: 'success' | 'error', text: string } | null>(null)

  useEffect(() => {
    fetchJobs()
    fetchVIX()
    const interval = setInterval(() => {
      fetchJobs()
      fetchVIX()
    }, 30000)
    return () => clearInterval(interval)
  }, [])

  const fetchJobs = async () => {
    try {
      const res = await fetch('http://localhost:8003/api/v1/status/jobs')
      if (res.ok) {
        const data = await res.json()
        setJobs(data.jobs || [])
      }
    } catch (err) {
      console.error('Failed to fetch jobs:', err)
    }
  }

  const fetchVIX = async () => {
    try {
      const res = await fetch('http://localhost:8003/api/v1/vix/latest')
      if (res.ok) {
        const data = await res.json()
        setVixData(data)
      }
    } catch (err) {
      console.error('Failed to fetch VIX:', err)
    }
  }

  const ingestPrices = async () => {
    setLoading(true)
    setMessage(null)
    try {
      const res = await fetch('http://localhost:8003/api/v1/ingest/prices', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          tickers: SECTOR_TICKERS,
          start_date: new Date(Date.now() - 180 * 24 * 60 * 60 * 1000).toISOString(),
          end_date: new Date().toISOString(),
        }),
      })
      const data = await res.json()
      if (res.ok) {
        setMessage({ type: 'success', text: `Ingested ${data.records_inserted} records for ${data.message}` })
        fetchJobs()
      } else {
        setMessage({ type: 'error', text: data.detail || 'Ingestion failed' })
      }
    } catch (err) {
      setMessage({ type: 'error', text: err instanceof Error ? err.message : 'Failed to ingest' })
    } finally {
      setLoading(false)
    }
  }

  const ingestVIX = async () => {
    setLoading(true)
    setMessage(null)
    try {
      const res = await fetch('http://localhost:8003/api/v1/ingest/vix', {
        method: 'POST',
      })
      const data = await res.json()
      if (res.ok) {
        setMessage({ type: 'success', text: 'VIX data ingested successfully' })
        fetchVIX()
        fetchJobs()
      } else {
        setMessage({ type: 'error', text: data.detail || 'VIX ingestion failed' })
      }
    } catch (err) {
      setMessage({ type: 'error', text: err instanceof Error ? err.message : 'Failed to ingest VIX' })
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen p-8">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-4xl font-bold mb-2">Data Ingestion Dashboard</h1>
          <p className="text-muted-foreground">
            Monitor and manage market data ingestion
          </p>
        </div>

        {/* Message */}
        {message && (
          <div
            className={`mb-6 p-4 rounded-lg border ${
              message.type === 'success'
                ? 'bg-green-500/10 border-green-500/20 text-green-500'
                : 'bg-red-500/10 border-red-500/20 text-red-500'
            }`}
          >
            {message.text}
          </div>
        )}

        {/* Quick Actions */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
          <div className="bg-card border border-border rounded-lg p-6">
            <h2 className="text-xl font-semibold mb-4">Ingest Price Data</h2>
            <p className="text-sm text-muted-foreground mb-4">
              Fetch historical price data for all sector ETFs (last 6 months)
            </p>
            <div className="flex flex-wrap gap-2 mb-4 text-xs">
              {SECTOR_TICKERS.map(ticker => (
                <span key={ticker} className="px-2 py-1 bg-accent rounded">
                  {ticker}
                </span>
              ))}
            </div>
            <button
              onClick={ingestPrices}
              disabled={loading}
              className="w-full px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:opacity-90 disabled:opacity-50"
            >
              {loading ? 'Ingesting...' : 'Ingest Prices'}
            </button>
          </div>

          <div className="bg-card border border-border rounded-lg p-6">
            <h2 className="text-xl font-semibold mb-4">Ingest VIX Complex</h2>
            <p className="text-sm text-muted-foreground mb-4">
              Fetch latest VIX, VVIX, VIX9D, VIX3M, VIX6M data
            </p>
            <div className="flex flex-wrap gap-2 mb-4 text-xs">
              <span className="px-2 py-1 bg-accent rounded">^VIX</span>
              <span className="px-2 py-1 bg-accent rounded">^VVIX</span>
              <span className="px-2 py-1 bg-accent rounded">^VIX9D</span>
              <span className="px-2 py-1 bg-accent rounded">^VIX3M</span>
              <span className="px-2 py-1 bg-accent rounded">^VIX6M</span>
            </div>
            <button
              onClick={ingestVIX}
              disabled={loading}
              className="w-full px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:opacity-90 disabled:opacity-50"
            >
              {loading ? 'Ingesting...' : 'Ingest VIX'}
            </button>
          </div>
        </div>

        {/* VIX Dashboard */}
        {vixData && (
          <div className="bg-card border border-border rounded-lg p-6 mb-8">
            <h2 className="text-xl font-semibold mb-4">Latest VIX Complex</h2>
            <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-7 gap-4">
              <div className="text-center p-4 border border-border rounded-lg">
                <div className="text-sm text-muted-foreground mb-1">VIX</div>
                <div className="text-2xl font-bold">{vixData.vix.toFixed(2)}</div>
              </div>
              <div className="text-center p-4 border border-border rounded-lg">
                <div className="text-sm text-muted-foreground mb-1">VVIX</div>
                <div className="text-2xl font-bold">{vixData.vvix.toFixed(2)}</div>
              </div>
              <div className="text-center p-4 border border-border rounded-lg">
                <div className="text-sm text-muted-foreground mb-1">VIX9D</div>
                <div className="text-2xl font-bold">{vixData.vix9d.toFixed(2)}</div>
              </div>
              <div className="text-center p-4 border border-border rounded-lg">
                <div className="text-sm text-muted-foreground mb-1">VIX3M</div>
                <div className="text-2xl font-bold">{vixData.vix3m.toFixed(2)}</div>
              </div>
              <div className="text-center p-4 border border-border rounded-lg">
                <div className="text-sm text-muted-foreground mb-1">VIX6M</div>
                <div className="text-2xl font-bold">{vixData.vix6m?.toFixed(2) || 'N/A'}</div>
              </div>
              <div className="text-center p-4 border border-border rounded-lg">
                <div className="text-sm text-muted-foreground mb-1">SPY</div>
                <div className="text-2xl font-bold">${vixData.spy_close.toFixed(2)}</div>
              </div>
              <div className="text-center p-4 border border-border rounded-lg">
                <div className="text-sm text-muted-foreground mb-1">VRP</div>
                <div className="text-2xl font-bold">{vixData.vrp.toFixed(2)}</div>
              </div>
            </div>
            <div className="mt-4 text-sm text-muted-foreground">
              <p>Term Structure: <span className="font-semibold">{vixData.term_structure}</span></p>
              <p>SPY 20d Realized Vol: <span className="font-semibold">{vixData.spy_realized_vol.toFixed(2)}%</span></p>
            </div>
          </div>
        )}

        {/* Recent Jobs */}
        <div className="bg-card border border-border rounded-lg p-6">
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-xl font-semibold">Recent Ingestion Jobs</h2>
            <button
              onClick={fetchJobs}
              className="text-sm px-3 py-1 border border-border rounded hover:bg-accent"
            >
              Refresh
            </button>
          </div>

          {jobs.length === 0 ? (
            <p className="text-center text-muted-foreground py-8">No ingestion jobs yet</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-border">
                    <th className="text-left py-3 px-4">Job ID</th>
                    <th className="text-left py-3 px-4">Status</th>
                    <th className="text-right py-3 px-4">Records</th>
                    <th className="text-right py-3 px-4">Duration</th>
                    <th className="text-left py-3 px-4">Message</th>
                  </tr>
                </thead>
                <tbody>
                  {jobs.map((job) => (
                    <tr key={job.job_id} className="border-b border-border hover:bg-accent/50">
                      <td className="py-3 px-4 font-mono text-sm">{job.job_id.slice(0, 8)}...</td>
                      <td className="py-3 px-4">
                        <span
                          className={`px-3 py-1 rounded-full text-sm font-medium ${
                            job.status === 'completed'
                              ? 'bg-green-500/20 text-green-500'
                              : job.status === 'failed'
                              ? 'bg-red-500/20 text-red-500'
                              : 'bg-yellow-500/20 text-yellow-500'
                          }`}
                        >
                          {job.status}
                        </span>
                      </td>
                      <td className="text-right py-3 px-4 font-mono">
                        {job.records_inserted !== undefined ? job.records_inserted : '-'}
                      </td>
                      <td className="text-right py-3 px-4 font-mono">
                        {job.duration_seconds !== undefined ? `${job.duration_seconds.toFixed(2)}s` : '-'}
                      </td>
                      <td className="py-3 px-4 text-sm">{job.message}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Info */}
        <div className="mt-6 text-sm text-muted-foreground">
          <p>
            Use this dashboard to manually trigger data ingestion for price data and VIX complex metrics.
            Jobs are processed asynchronously and their status will update automatically.
          </p>
        </div>
      </div>
    </div>
  )
}
