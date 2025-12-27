'use client'

import { useState, useEffect } from 'react'
import { useAuth } from '@/contexts/AuthContext'
import { useRouter } from 'next/navigation'
import ProtectedRoute from '@/components/ProtectedRoute'

interface UserSettings {
  apiKeys?: {
    polygon?: string
    tradier?: string
    alphaVantage?: string
  }
  riskParameters?: {
    maxPositionSize: number
    maxPortfolioSize: number
    varLimit: number
    correlationThreshold: number
  }
  databaseConfig?: {
    timescaleUrl?: string
    postgresUrl?: string
  }
  servicePorts?: {
    macroEngine: number
    rrgService: number
    dataIngestion: number
    tradeConstructor: number
    riskEngine: number
    volSurface: number
    backtesting: number
    auth: number
  }
}

type TabType = 'profile' | 'apikeys' | 'risk' | 'database' | 'services'

function SettingsContent() {
  const { user, token, logout } = useAuth()
  const router = useRouter()
  const [activeTab, setActiveTab] = useState<TabType>('profile')
  const [settings, setSettings] = useState<UserSettings | null>(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null)

  const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8008'

  // Profile form state
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')

  // API Keys form state
  const [polygonKey, setPolygonKey] = useState('')
  const [tradierKey, setTradierKey] = useState('')
  const [alphaVantageKey, setAlphaVantageKey] = useState('')

  // Risk Parameters form state
  const [maxPositionSize, setMaxPositionSize] = useState('100000')
  const [maxPortfolioSize, setMaxPortfolioSize] = useState('1000000')
  const [varLimit, setVarLimit] = useState('50000')
  const [correlationThreshold, setCorrelationThreshold] = useState('0.7')

  useEffect(() => {
    if (!user) {
      router.push('/login')
      return
    }

    // Load user data
    setFullName(user.full_name || '')
    setEmail(user.email)

    // Load user settings
    fetchSettings()
  }, [user, router])

  const fetchSettings = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/auth/settings`, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      })

      if (!response.ok) {
        throw new Error('Failed to fetch settings')
      }

      const data = await response.json()
      setSettings(data)

      // Populate form fields
      if (data.apiKeys) {
        setPolygonKey(data.apiKeys.polygon || '')
        setTradierKey(data.apiKeys.tradier || '')
        setAlphaVantageKey(data.apiKeys.alphaVantage || '')
      }

      if (data.riskParameters) {
        setMaxPositionSize(data.riskParameters.maxPositionSize?.toString() || '100000')
        setMaxPortfolioSize(data.riskParameters.maxPortfolioSize?.toString() || '1000000')
        setVarLimit(data.riskParameters.varLimit?.toString() || '50000')
        setCorrelationThreshold(
          data.riskParameters.correlationThreshold?.toString() || '0.7'
        )
      }

      setLoading(false)
    } catch (error) {
      console.error('Error fetching settings:', error)
      setLoading(false)
    }
  }

  const saveSettings = async (updatedSettings: Partial<UserSettings>) => {
    setSaving(true)
    setMessage(null)

    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/auth/settings`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify(updatedSettings),
      })

      if (!response.ok) {
        throw new Error('Failed to save settings')
      }

      setMessage({ type: 'success', text: 'Settings saved successfully!' })
      await fetchSettings()
    } catch (error) {
      console.error('Error saving settings:', error)
      setMessage({ type: 'error', text: 'Failed to save settings' })
    } finally {
      setSaving(false)
    }
  }

  const handleProfileUpdate = async (e: React.FormEvent) => {
    e.preventDefault()

    // If changing password, validate
    if (newPassword) {
      if (newPassword !== confirmPassword) {
        setMessage({ type: 'error', text: 'Passwords do not match' })
        return
      }
      if (newPassword.length < 8) {
        setMessage({ type: 'error', text: 'Password must be at least 8 characters' })
        return
      }
      if (!currentPassword) {
        setMessage({ type: 'error', text: 'Current password is required' })
        return
      }
    }

    await saveSettings({
      profile: {
        fullName,
        currentPassword: currentPassword || undefined,
        newPassword: newPassword || undefined,
      },
    } as any)

    // Clear password fields
    setCurrentPassword('')
    setNewPassword('')
    setConfirmPassword('')
  }

  const handleApiKeysUpdate = async (e: React.FormEvent) => {
    e.preventDefault()

    await saveSettings({
      apiKeys: {
        polygon: polygonKey,
        tradier: tradierKey,
        alphaVantage: alphaVantageKey,
      },
    })
  }

  const handleRiskParametersUpdate = async (e: React.FormEvent) => {
    e.preventDefault()

    await saveSettings({
      riskParameters: {
        maxPositionSize: parseFloat(maxPositionSize),
        maxPortfolioSize: parseFloat(maxPortfolioSize),
        varLimit: parseFloat(varLimit),
        correlationThreshold: parseFloat(correlationThreshold),
      },
    })
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-xl">Loading settings...</div>
      </div>
    )
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold mb-8">Settings</h1>

      {/* Message Banner */}
      {message && (
        <div
          className={`mb-6 p-4 rounded-lg ${
            message.type === 'success'
              ? 'bg-green-100 text-green-800'
              : 'bg-red-100 text-red-800'
          }`}
        >
          {message.text}
        </div>
      )}

      {/* Tabs */}
      <div className="flex space-x-4 border-b border-gray-200 mb-6 overflow-x-auto">
        <button
          onClick={() => setActiveTab('profile')}
          className={`px-4 py-2 font-medium whitespace-nowrap ${
            activeTab === 'profile'
              ? 'text-blue-600 border-b-2 border-blue-600'
              : 'text-gray-600 hover:text-gray-800'
          }`}
        >
          Profile
        </button>
        <button
          onClick={() => setActiveTab('apikeys')}
          className={`px-4 py-2 font-medium whitespace-nowrap ${
            activeTab === 'apikeys'
              ? 'text-blue-600 border-b-2 border-blue-600'
              : 'text-gray-600 hover:text-gray-800'
          }`}
        >
          API Keys
        </button>
        <button
          onClick={() => setActiveTab('risk')}
          className={`px-4 py-2 font-medium whitespace-nowrap ${
            activeTab === 'risk'
              ? 'text-blue-600 border-b-2 border-blue-600'
              : 'text-gray-600 hover:text-gray-800'
          }`}
        >
          Risk Parameters
        </button>
        <button
          onClick={() => setActiveTab('database')}
          className={`px-4 py-2 font-medium whitespace-nowrap ${
            activeTab === 'database'
              ? 'text-blue-600 border-b-2 border-blue-600'
              : 'text-gray-600 hover:text-gray-800'
          }`}
        >
          Database
        </button>
        <button
          onClick={() => setActiveTab('services')}
          className={`px-4 py-2 font-medium whitespace-nowrap ${
            activeTab === 'services'
              ? 'text-blue-600 border-b-2 border-blue-600'
              : 'text-gray-600 hover:text-gray-800'
          }`}
        >
          Services
        </button>
      </div>

      {/* Profile Tab */}
      {activeTab === 'profile' && (
        <form onSubmit={handleProfileUpdate} className="max-w-2xl space-y-6">
          <div>
            <label className="block text-sm font-medium mb-2">Full Name</label>
            <input
              type="text"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">Email</label>
            <input
              type="email"
              value={email}
              disabled
              className="w-full p-3 border border-gray-300 rounded-lg bg-gray-100 cursor-not-allowed"
            />
            <p className="text-sm text-gray-500 mt-1">Email cannot be changed</p>
          </div>

          <div className="border-t pt-6">
            <h3 className="text-lg font-semibold mb-4">Change Password</h3>

            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium mb-2">Current Password</label>
                <input
                  type="password"
                  value={currentPassword}
                  onChange={(e) => setCurrentPassword(e.target.value)}
                  className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                />
              </div>

              <div>
                <label className="block text-sm font-medium mb-2">New Password</label>
                <input
                  type="password"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                />
              </div>

              <div>
                <label className="block text-sm font-medium mb-2">
                  Confirm New Password
                </label>
                <input
                  type="password"
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                />
              </div>
            </div>
          </div>

          <button
            type="submit"
            disabled={saving}
            className="w-full bg-blue-600 text-white py-3 rounded-lg font-medium hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
          >
            {saving ? 'Saving...' : 'Save Profile'}
          </button>
        </form>
      )}

      {/* API Keys Tab */}
      {activeTab === 'apikeys' && (
        <form onSubmit={handleApiKeysUpdate} className="max-w-2xl space-y-6">
          <div>
            <label className="block text-sm font-medium mb-2">Polygon.io API Key</label>
            <input
              type="password"
              value={polygonKey}
              onChange={(e) => setPolygonKey(e.target.value)}
              placeholder="Enter your Polygon.io API key"
              className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
            <p className="text-sm text-gray-500 mt-1">Used for real-time market data</p>
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">Tradier API Key</label>
            <input
              type="password"
              value={tradierKey}
              onChange={(e) => setTradierKey(e.target.value)}
              placeholder="Enter your Tradier API key"
              className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
            <p className="text-sm text-gray-500 mt-1">Used for options data and trading</p>
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">
              Alpha Vantage API Key
            </label>
            <input
              type="password"
              value={alphaVantageKey}
              onChange={(e) => setAlphaVantageKey(e.target.value)}
              placeholder="Enter your Alpha Vantage API key"
              className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
            <p className="text-sm text-gray-500 mt-1">
              Used for historical data and fundamentals
            </p>
          </div>

          <button
            type="submit"
            disabled={saving}
            className="w-full bg-blue-600 text-white py-3 rounded-lg font-medium hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
          >
            {saving ? 'Saving...' : 'Save API Keys'}
          </button>
        </form>
      )}

      {/* Risk Parameters Tab */}
      {activeTab === 'risk' && (
        <form onSubmit={handleRiskParametersUpdate} className="max-w-2xl space-y-6">
          <div>
            <label className="block text-sm font-medium mb-2">
              Max Position Size ($)
            </label>
            <input
              type="number"
              value={maxPositionSize}
              onChange={(e) => setMaxPositionSize(e.target.value)}
              className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
            <p className="text-sm text-gray-500 mt-1">
              Maximum dollar amount for a single position
            </p>
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">
              Max Portfolio Size ($)
            </label>
            <input
              type="number"
              value={maxPortfolioSize}
              onChange={(e) => setMaxPortfolioSize(e.target.value)}
              className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
            <p className="text-sm text-gray-500 mt-1">Maximum total portfolio value</p>
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">VaR Limit ($)</label>
            <input
              type="number"
              value={varLimit}
              onChange={(e) => setVarLimit(e.target.value)}
              className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
            <p className="text-sm text-gray-500 mt-1">
              Value at Risk limit (95% confidence)
            </p>
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">
              Correlation Threshold
            </label>
            <input
              type="number"
              step="0.1"
              min="0"
              max="1"
              value={correlationThreshold}
              onChange={(e) => setCorrelationThreshold(e.target.value)}
              className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
            <p className="text-sm text-gray-500 mt-1">
              Maximum allowed correlation between positions (0-1)
            </p>
          </div>

          <button
            type="submit"
            disabled={saving}
            className="w-full bg-blue-600 text-white py-3 rounded-lg font-medium hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
          >
            {saving ? 'Saving...' : 'Save Risk Parameters'}
          </button>
        </form>
      )}

      {/* Database Tab */}
      {activeTab === 'database' && (
        <div className="max-w-2xl space-y-6">
          <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
            <p className="text-sm text-yellow-800">
              <strong>Warning:</strong> Database configuration is currently managed through
              environment variables. Changing these settings requires restarting the backend
              services.
            </p>
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">PostgreSQL URL</label>
            <input
              type="text"
              value={
                settings?.databaseConfig?.postgresUrl ||
                'postgresql://postgres:***@localhost:5432/hedgefund'
              }
              disabled
              className="w-full p-3 border border-gray-300 rounded-lg bg-gray-100 cursor-not-allowed"
            />
            <p className="text-sm text-gray-500 mt-1">Configured in .env file</p>
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">TimescaleDB URL</label>
            <input
              type="text"
              value={
                settings?.databaseConfig?.timescaleUrl ||
                'postgresql://postgres:***@localhost:5432/timescale'
              }
              disabled
              className="w-full p-3 border border-gray-300 rounded-lg bg-gray-100 cursor-not-allowed"
            />
            <p className="text-sm text-gray-500 mt-1">Configured in .env file</p>
          </div>

          <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
            <p className="text-sm text-blue-800">
              To change database settings, edit the <code>.env</code> file in the backend
              directory and restart services.
            </p>
          </div>
        </div>
      )}

      {/* Services Tab */}
      {activeTab === 'services' && (
        <div className="max-w-4xl space-y-6">
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-6">
            <p className="text-sm text-blue-800">
              Service ports are configured in <code>shared/config/settings.py</code>
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            <div className="border rounded-lg p-4 bg-white shadow">
              <h4 className="font-medium mb-2">Macro Engine</h4>
              <p className="text-2xl font-bold text-blue-600">8001</p>
              <p className="text-sm text-gray-500">Economic indicators</p>
            </div>

            <div className="border rounded-lg p-4 bg-white shadow">
              <h4 className="font-medium mb-2">RRG Service</h4>
              <p className="text-2xl font-bold text-blue-600">8002</p>
              <p className="text-sm text-gray-500">Relative rotation graphs</p>
            </div>

            <div className="border rounded-lg p-4 bg-white shadow">
              <h4 className="font-medium mb-2">Data Ingestion</h4>
              <p className="text-2xl font-bold text-blue-600">8003</p>
              <p className="text-sm text-gray-500">Market data ingestion</p>
            </div>

            <div className="border rounded-lg p-4 bg-white shadow">
              <h4 className="font-medium mb-2">Trade Constructor</h4>
              <p className="text-2xl font-bold text-blue-600">8004</p>
              <p className="text-sm text-gray-500">Trade building</p>
            </div>

            <div className="border rounded-lg p-4 bg-white shadow">
              <h4 className="font-medium mb-2">Risk Engine</h4>
              <p className="text-2xl font-bold text-blue-600">8005</p>
              <p className="text-sm text-gray-500">Risk analysis</p>
            </div>

            <div className="border rounded-lg p-4 bg-white shadow">
              <h4 className="font-medium mb-2">Vol Surface</h4>
              <p className="text-2xl font-bold text-blue-600">8006</p>
              <p className="text-sm text-gray-500">Volatility surfaces</p>
            </div>

            <div className="border rounded-lg p-4 bg-white shadow">
              <h4 className="font-medium mb-2">Backtesting</h4>
              <p className="text-2xl font-bold text-blue-600">8007</p>
              <p className="text-sm text-gray-500">Strategy testing</p>
            </div>

            <div className="border rounded-lg p-4 bg-white shadow">
              <h4 className="font-medium mb-2">Auth Service</h4>
              <p className="text-2xl font-bold text-blue-600">8008</p>
              <p className="text-sm text-gray-500">Authentication</p>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default function SettingsPage() {
  return (
    <ProtectedRoute>
      <SettingsContent />
    </ProtectedRoute>
  )
}
