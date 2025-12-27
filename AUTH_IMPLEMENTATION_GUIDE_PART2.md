# Authentication System Implementation Guide - Part 2

## Table of Contents
- [Settings Page Implementation](#settings-page-implementation)
- [Testing Procedures](#testing-procedures)
- [Security Best Practices](#security-best-practices)
- [Deployment Checklist](#deployment-checklist)

---

## Settings Page Implementation

### Overview
The Settings page provides a multi-tab interface for users to manage:
- Profile information (name, email, password)
- API Keys (Polygon, Tradier, Alpha Vantage)
- Risk Parameters (position sizes, VaR limits)
- Database Configuration (connection strings)
- Service Ports & Endpoints

### File: `frontend/app/settings/page.tsx`

```typescript
'use client'

import { useState, useEffect } from 'react'
import { useAuth } from '@/contexts/AuthContext'
import { useRouter } from 'next/navigation'

interface UserSettings {
  apiKeys: {
    polygon?: string
    tradier?: string
    alphaVantage?: string
  }
  riskParameters: {
    maxPositionSize: number
    maxPortfolioSize: number
    varLimit: number
    correlationThreshold: number
  }
  databaseConfig: {
    timescaleUrl?: string
    postgresUrl?: string
  }
  servicePorts: {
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

export default function SettingsPage() {
  const { user, token, logout } = useAuth()
  const router = useRouter()
  const [activeTab, setActiveTab] = useState<TabType>('profile')
  const [settings, setSettings] = useState<UserSettings | null>(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null)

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

    // Load user data and settings
    setFullName(user.full_name || '')
    setEmail(user.email)

    // Load user settings from backend
    fetchSettings()
  }, [user, router])

  const fetchSettings = async () => {
    try {
      const response = await fetch('http://localhost:8008/api/v1/auth/settings', {
        headers: {
          'Authorization': `Bearer ${token}`,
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
        setCorrelationThreshold(data.riskParameters.correlationThreshold?.toString() || '0.7')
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
      const response = await fetch('http://localhost:8008/api/v1/auth/settings', {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`,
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
    })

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
            message.type === 'success' ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
          }`}
        >
          {message.text}
        </div>
      )}

      {/* Tabs */}
      <div className="flex space-x-4 border-b border-gray-200 mb-6">
        <button
          onClick={() => setActiveTab('profile')}
          className={`px-4 py-2 font-medium ${
            activeTab === 'profile'
              ? 'text-blue-600 border-b-2 border-blue-600'
              : 'text-gray-600 hover:text-gray-800'
          }`}
        >
          Profile
        </button>
        <button
          onClick={() => setActiveTab('apikeys')}
          className={`px-4 py-2 font-medium ${
            activeTab === 'apikeys'
              ? 'text-blue-600 border-b-2 border-blue-600'
              : 'text-gray-600 hover:text-gray-800'
          }`}
        >
          API Keys
        </button>
        <button
          onClick={() => setActiveTab('risk')}
          className={`px-4 py-2 font-medium ${
            activeTab === 'risk'
              ? 'text-blue-600 border-b-2 border-blue-600'
              : 'text-gray-600 hover:text-gray-800'
          }`}
        >
          Risk Parameters
        </button>
        <button
          onClick={() => setActiveTab('database')}
          className={`px-4 py-2 font-medium ${
            activeTab === 'database'
              ? 'text-blue-600 border-b-2 border-blue-600'
              : 'text-gray-600 hover:text-gray-800'
          }`}
        >
          Database
        </button>
        <button
          onClick={() => setActiveTab('services')}
          className={`px-4 py-2 font-medium ${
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
                <label className="block text-sm font-medium mb-2">Confirm New Password</label>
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
            <label className="block text-sm font-medium mb-2">Alpha Vantage API Key</label>
            <input
              type="password"
              value={alphaVantageKey}
              onChange={(e) => setAlphaVantageKey(e.target.value)}
              placeholder="Enter your Alpha Vantage API key"
              className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
            <p className="text-sm text-gray-500 mt-1">Used for historical data and fundamentals</p>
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
            <label className="block text-sm font-medium mb-2">Max Position Size ($)</label>
            <input
              type="number"
              value={maxPositionSize}
              onChange={(e) => setMaxPositionSize(e.target.value)}
              className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
            <p className="text-sm text-gray-500 mt-1">Maximum dollar amount for a single position</p>
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">Max Portfolio Size ($)</label>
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
            <p className="text-sm text-gray-500 mt-1">Value at Risk limit (95% confidence)</p>
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">Correlation Threshold</label>
            <input
              type="number"
              step="0.1"
              min="0"
              max="1"
              value={correlationThreshold}
              onChange={(e) => setCorrelationThreshold(e.target.value)}
              className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
            <p className="text-sm text-gray-500 mt-1">Maximum allowed correlation between positions (0-1)</p>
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
              <strong>Warning:</strong> Database configuration is currently managed through environment variables.
              Changing these settings requires restarting the backend services.
            </p>
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">PostgreSQL URL</label>
            <input
              type="text"
              value={settings?.databaseConfig?.postgresUrl || 'postgresql://postgres:***@localhost:5432/hedgefund'}
              disabled
              className="w-full p-3 border border-gray-300 rounded-lg bg-gray-100 cursor-not-allowed"
            />
            <p className="text-sm text-gray-500 mt-1">Configured in .env file</p>
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">TimescaleDB URL</label>
            <input
              type="text"
              value={settings?.databaseConfig?.timescaleUrl || 'postgresql://postgres:***@localhost:5432/timescale'}
              disabled
              className="w-full p-3 border border-gray-300 rounded-lg bg-gray-100 cursor-not-allowed"
            />
            <p className="text-sm text-gray-500 mt-1">Configured in .env file</p>
          </div>

          <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
            <p className="text-sm text-blue-800">
              To change database settings, edit the <code>.env</code> file in the backend directory and restart services.
            </p>
          </div>
        </div>
      )}

      {/* Services Tab */}
      {activeTab === 'services' && (
        <div className="max-w-2xl space-y-6">
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-6">
            <p className="text-sm text-blue-800">
              Service ports are configured in <code>shared/config/settings.py</code>
            </p>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="border rounded-lg p-4">
              <h4 className="font-medium mb-2">Macro Engine</h4>
              <p className="text-2xl font-bold text-blue-600">8001</p>
              <p className="text-sm text-gray-500">Economic indicators</p>
            </div>

            <div className="border rounded-lg p-4">
              <h4 className="font-medium mb-2">RRG Service</h4>
              <p className="text-2xl font-bold text-blue-600">8002</p>
              <p className="text-sm text-gray-500">Relative rotation graphs</p>
            </div>

            <div className="border rounded-lg p-4">
              <h4 className="font-medium mb-2">Data Ingestion</h4>
              <p className="text-2xl font-bold text-blue-600">8003</p>
              <p className="text-sm text-gray-500">Market data ingestion</p>
            </div>

            <div className="border rounded-lg p-4">
              <h4 className="font-medium mb-2">Trade Constructor</h4>
              <p className="text-2xl font-bold text-blue-600">8004</p>
              <p className="text-sm text-gray-500">Trade building</p>
            </div>

            <div className="border rounded-lg p-4">
              <h4 className="font-medium mb-2">Risk Engine</h4>
              <p className="text-2xl font-bold text-blue-600">8005</p>
              <p className="text-sm text-gray-500">Risk analysis</p>
            </div>

            <div className="border rounded-lg p-4">
              <h4 className="font-medium mb-2">Vol Surface</h4>
              <p className="text-2xl font-bold text-blue-600">8006</p>
              <p className="text-sm text-gray-500">Volatility surfaces</p>
            </div>

            <div className="border rounded-lg p-4">
              <h4 className="font-medium mb-2">Backtesting</h4>
              <p className="text-2xl font-bold text-blue-600">8007</p>
              <p className="text-sm text-gray-500">Strategy testing</p>
            </div>

            <div className="border rounded-lg p-4">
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
```

---

## Testing Procedures

### Backend Testing

#### 1. Unit Tests for Auth Service

Create `backend/services/auth-service/test_main.py`:

```python
import pytest
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from main import app, get_password_hash, verify_password, create_access_token
from shared.models.user import User, Base

# Test database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture
def client():
    Base.metadata.create_all(bind=engine)
    yield TestClient(app)
    Base.metadata.drop_all(bind=engine)

def test_password_hashing():
    """Test password hashing and verification."""
    password = "testpassword123"
    hashed = get_password_hash(password)

    assert hashed != password
    assert verify_password(password, hashed)
    assert not verify_password("wrongpassword", hashed)

def test_create_access_token():
    """Test JWT token creation."""
    data = {"sub": 1}
    token = create_access_token(data)

    assert token is not None
    assert len(token) > 0

def test_register_user(client):
    """Test user registration."""
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "username": "testuser",
            "password": "testpass123",
            "full_name": "Test User"
        }
    )

    assert response.status_code == 201
    data = response.json()
    assert "access_token" in data
    assert data["user"]["email"] == "test@example.com"
    assert data["user"]["username"] == "testuser"

def test_register_duplicate_email(client):
    """Test duplicate email registration."""
    # Register first user
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "username": "testuser1",
            "password": "testpass123"
        }
    )

    # Try to register with same email
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "username": "testuser2",
            "password": "testpass123"
        }
    )

    assert response.status_code == 400
    assert "Email already registered" in response.json()["detail"]

def test_login(client):
    """Test user login."""
    # Register user
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "username": "testuser",
            "password": "testpass123"
        }
    )

    # Login
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "test@example.com",
            "password": "testpass123"
        }
    )

    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"

def test_login_invalid_credentials(client):
    """Test login with invalid credentials."""
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "nonexistent@example.com",
            "password": "wrongpass"
        }
    )

    assert response.status_code == 401

def test_get_current_user(client):
    """Test getting current user info."""
    # Register and get token
    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "username": "testuser",
            "password": "testpass123"
        }
    )
    token = register_response.json()["access_token"]

    # Get user info
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "test@example.com"
    assert data["username"] == "testuser"

def test_get_user_settings(client):
    """Test getting and updating user settings."""
    # Register and get token
    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "username": "testuser",
            "password": "testpass123"
        }
    )
    token = register_response.json()["access_token"]

    # Update settings
    settings_data = {
        "apiKeys": {
            "polygon": "test_key_123"
        },
        "riskParameters": {
            "maxPositionSize": 100000
        }
    }

    response = client.put(
        "/api/v1/auth/settings",
        headers={"Authorization": f"Bearer {token}"},
        json=settings_data
    )

    assert response.status_code == 200

    # Get settings
    response = client.get(
        "/api/v1/auth/settings",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["apiKeys"]["polygon"] == "test_key_123"
```

#### 2. Run Backend Tests

```bash
cd backend/services/auth-service
pytest test_main.py -v
```

### Frontend Testing

#### 1. Auth Context Tests

Create `frontend/__tests__/AuthContext.test.tsx`:

```typescript
import { render, screen, waitFor } from '@testing-library/react'
import { AuthProvider, useAuth } from '@/contexts/AuthContext'
import { act } from 'react-dom/test-utils'

// Mock fetch
global.fetch = jest.fn()

function TestComponent() {
  const { user, isAuthenticated, login, logout } = useAuth()

  return (
    <div>
      <div data-testid="auth-status">
        {isAuthenticated ? 'Authenticated' : 'Not authenticated'}
      </div>
      {user && <div data-testid="user-email">{user.email}</div>}
      <button onClick={() => login('test@example.com', 'password')}>
        Login
      </button>
      <button onClick={logout}>Logout</button>
    </div>
  )
}

describe('AuthContext', () => {
  beforeEach(() => {
    localStorage.clear()
    ;(global.fetch as jest.Mock).mockClear()
  })

  it('starts with unauthenticated state', () => {
    render(
      <AuthProvider>
        <TestComponent />
      </AuthProvider>
    )

    expect(screen.getByTestId('auth-status')).toHaveTextContent('Not authenticated')
  })

  it('authenticates user on successful login', async () => {
    const mockResponse = {
      access_token: 'test_token',
      user: {
        id: 1,
        email: 'test@example.com',
        username: 'testuser',
      },
    }

    ;(global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => mockResponse,
    })

    render(
      <AuthProvider>
        <TestComponent />
      </AuthProvider>
    )

    await act(async () => {
      screen.getByText('Login').click()
    })

    await waitFor(() => {
      expect(screen.getByTestId('auth-status')).toHaveTextContent('Authenticated')
      expect(screen.getByTestId('user-email')).toHaveTextContent('test@example.com')
    })
  })

  it('clears authentication on logout', async () => {
    // Setup authenticated state
    localStorage.setItem('token', 'test_token')
    localStorage.setItem('user', JSON.stringify({
      id: 1,
      email: 'test@example.com',
    }))

    render(
      <AuthProvider>
        <TestComponent />
      </AuthProvider>
    )

    await act(async () => {
      screen.getByText('Logout').click()
    })

    expect(screen.getByTestId('auth-status')).toHaveTextContent('Not authenticated')
    expect(localStorage.getItem('token')).toBeNull()
  })
})
```

#### 2. Login Page Tests

Create `frontend/__tests__/login.test.tsx`:

```typescript
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import LoginPage from '@/app/login/page'
import { AuthProvider } from '@/contexts/AuthContext'

jest.mock('next/navigation', () => ({
  useRouter: () => ({
    push: jest.fn(),
  }),
}))

global.fetch = jest.fn()

describe('Login Page', () => {
  beforeEach(() => {
    ;(global.fetch as jest.Mock).mockClear()
  })

  it('renders login form', () => {
    render(
      <AuthProvider>
        <LoginPage />
      </AuthProvider>
    )

    expect(screen.getByLabelText(/email/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/password/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /login/i })).toBeInTheDocument()
  })

  it('shows validation errors for empty fields', async () => {
    render(
      <AuthProvider>
        <LoginPage />
      </AuthProvider>
    )

    fireEvent.click(screen.getByRole('button', { name: /login/i }))

    await waitFor(() => {
      expect(screen.getByText(/email is required/i)).toBeInTheDocument()
      expect(screen.getByText(/password is required/i)).toBeInTheDocument()
    })
  })

  it('submits form with valid data', async () => {
    ;(global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        access_token: 'test_token',
        user: { email: 'test@example.com' },
      }),
    })

    render(
      <AuthProvider>
        <LoginPage />
      </AuthProvider>
    )

    fireEvent.change(screen.getByLabelText(/email/i), {
      target: { value: 'test@example.com' },
    })
    fireEvent.change(screen.getByLabelText(/password/i), {
      target: { value: 'password123' },
    })
    fireEvent.click(screen.getByRole('button', { name: /login/i }))

    await waitFor(() => {
      expect(global.fetch).toHaveBeenCalledWith(
        'http://localhost:8008/api/v1/auth/login',
        expect.objectContaining({
          method: 'POST',
          body: JSON.stringify({
            email: 'test@example.com',
            password: 'password123',
          }),
        })
      )
    })
  })
})
```

#### 3. Run Frontend Tests

```bash
cd frontend
npm test
```

### Integration Testing

#### Manual Integration Test Checklist

1. **Registration Flow**
   - [ ] Navigate to `/register`
   - [ ] Fill in all fields with valid data
   - [ ] Submit form
   - [ ] Verify redirect to `/dashboard`
   - [ ] Verify user data appears in UI

2. **Login Flow**
   - [ ] Navigate to `/login`
   - [ ] Enter valid credentials
   - [ ] Submit form
   - [ ] Verify redirect to `/dashboard`
   - [ ] Verify token stored in localStorage

3. **Protected Routes**
   - [ ] Log out
   - [ ] Try to access `/dashboard` directly
   - [ ] Verify redirect to `/login`
   - [ ] Log in
   - [ ] Verify redirect back to `/dashboard`

4. **Settings Management**
   - [ ] Navigate to `/settings`
   - [ ] Update profile information
   - [ ] Verify success message
   - [ ] Refresh page and verify changes persist
   - [ ] Update API keys
   - [ ] Update risk parameters
   - [ ] Verify all changes saved to backend

5. **Token Expiration**
   - [ ] Log in
   - [ ] Wait 30 minutes (or modify JWT expiry for testing)
   - [ ] Try to make authenticated request
   - [ ] Verify 401 response
   - [ ] Verify redirect to `/login`

6. **Logout Flow**
   - [ ] Click logout button
   - [ ] Verify redirect to `/login`
   - [ ] Verify token removed from localStorage
   - [ ] Try to access protected route
   - [ ] Verify redirect to `/login`

---

## Security Best Practices

### 1. HTTPS Configuration

**Production Deployment (Nginx)**:

```nginx
server {
    listen 443 ssl http2;
    server_name yourdomain.com;

    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;

    # Modern SSL configuration
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;

    # HSTS
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;

    # Frontend
    location / {
        proxy_pass http://localhost:3001;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }

    # Backend API
    location /api/ {
        proxy_pass http://localhost:8008;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}

# Redirect HTTP to HTTPS
server {
    listen 80;
    server_name yourdomain.com;
    return 301 https://$server_name$request_uri;
}
```

### 2. JWT Security Best Practices

**Token Rotation** (Add to `backend/services/auth-service/main.py`):

```python
from datetime import datetime, timedelta
from typing import Optional

# Add refresh token endpoint
@app.post("/api/v1/auth/refresh", response_model=TokenResponse)
async def refresh_token(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    session: AsyncSession = Depends(get_postgres_session),
) -> TokenResponse:
    """
    Refresh access token.
    """
    # Verify old token
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"verify_exp": False}  # Allow expired tokens for refresh
        )
        user_id: int = payload.get("sub")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

    # Get user
    result = await session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive")

    # Create new token
    access_token_expires = timedelta(minutes=settings.jwt_access_token_expire_minutes)
    access_token = create_access_token(data={"sub": user.id}, expires_delta=access_token_expires)

    return TokenResponse(
        access_token=access_token,
        expires_in=settings.jwt_access_token_expire_minutes * 60,
        user={
            "id": user.id,
            "email": user.email,
            "username": user.username,
            "full_name": user.full_name,
            "is_superuser": user.is_superuser,
        },
    )
```

**Token Blacklisting** (for logout):

```python
# Add to shared/models/user.py
class TokenBlacklist(Base):
    """Blacklisted tokens (for logout)."""

    __tablename__ = "token_blacklist"

    id = Column(Integer, primary_key=True, index=True)
    token_hash = Column(String(255), nullable=False, unique=True, index=True)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

# Modify get_current_user to check blacklist
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    session: AsyncSession = Depends(get_postgres_session),
) -> User:
    # ... existing code ...

    # Check if token is blacklisted
    token_hash = hashlib.sha256(credentials.credentials.encode()).hexdigest()
    result = await session.execute(
        select(TokenBlacklist).where(TokenBlacklist.token_hash == token_hash)
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=401, detail="Token has been revoked")

    # ... rest of existing code ...
```

### 3. Password Policy Enforcement

Update `backend/services/auth-service/main.py`:

```python
import re

def validate_password(password: str) -> tuple[bool, str]:
    """
    Validate password strength.
    Returns (is_valid, error_message)
    """
    if len(password) < 8:
        return False, "Password must be at least 8 characters long"

    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter"

    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter"

    if not re.search(r"[0-9]", password):
        return False, "Password must contain at least one number"

    if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
        return False, "Password must contain at least one special character"

    return True, ""

# Update register endpoint
@app.post("/api/v1/auth/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(request: RegisterRequest, session: AsyncSession = Depends(get_postgres_session)) -> TokenResponse:
    # Validate password
    is_valid, error_message = validate_password(request.password)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_message)

    # ... rest of existing code ...
```

### 4. Rate Limiting

Install slowapi:

```bash
pip install slowapi
```

Add to `backend/services/auth-service/main.py`:

```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Apply rate limiting to auth endpoints
@app.post("/api/v1/auth/register", response_model=TokenResponse)
@limiter.limit("5/hour")  # 5 registrations per hour per IP
async def register(request: RegisterRequest, session: AsyncSession = Depends(get_postgres_session)):
    # ... existing code ...

@app.post("/api/v1/auth/login", response_model=TokenResponse)
@limiter.limit("10/minute")  # 10 login attempts per minute per IP
async def login(request: LoginRequest, session: AsyncSession = Depends(get_postgres_session)):
    # ... existing code ...
```

### 5. CORS Configuration

Update CORS settings in `backend/services/auth-service/main.py`:

```python
# Development
if settings.debug:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "http://localhost:3001"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
# Production
else:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["https://yourdomain.com"],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Content-Type", "Authorization"],
    )
```

### 6. SQL Injection Prevention

**Already Protected** by using SQLAlchemy ORM:

```python
# SAFE - parameterized query
result = await session.execute(
    select(User).where(User.email == request.email)
)

# UNSAFE - never do this
query = f"SELECT * FROM users WHERE email = '{request.email}'"
```

### 7. XSS Prevention

**Frontend** - React automatically escapes content, but be careful with:

```typescript
// SAFE - React escapes by default
<div>{user.name}</div>

// UNSAFE - dangerouslySetInnerHTML
<div dangerouslySetInnerHTML={{ __html: user.bio }} />

// SAFE - sanitize first
import DOMPurify from 'dompurify'
<div dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(user.bio) }} />
```

### 8. Environment Variables Security

**Never commit** `.env` files. Add to `.gitignore`:

```
.env
.env.local
.env.production
*.env
```

**Use different secrets** for development and production:

```bash
# Generate strong JWT secret
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

### 9. Audit Logging

Create `backend/shared/models/audit.py`:

```python
from datetime import datetime
from sqlalchemy import Column, DateTime, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from shared.models.base import Base

class AuditLog(Base):
    """Audit log for security events."""

    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=True, index=True)
    action = Column(String(100), nullable=False, index=True)
    resource = Column(String(100), nullable=True)
    ip_address = Column(String(50), nullable=True)
    user_agent = Column(Text, nullable=True)
    details = Column(JSONB, default={}, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
```

Add logging to auth endpoints:

```python
from shared.models.audit import AuditLog
from fastapi import Request

async def log_audit(
    session: AsyncSession,
    user_id: Optional[int],
    action: str,
    resource: str,
    request: Request,
    details: dict = None
):
    """Log security event."""
    log_entry = AuditLog(
        user_id=user_id,
        action=action,
        resource=resource,
        ip_address=request.client.host,
        user_agent=request.headers.get("user-agent"),
        details=details or {},
    )
    session.add(log_entry)
    await session.commit()

# Use in endpoints
@app.post("/api/v1/auth/login", response_model=TokenResponse)
async def login(
    request: LoginRequest,
    http_request: Request,
    session: AsyncSession = Depends(get_postgres_session)
) -> TokenResponse:
    # ... existing authentication logic ...

    # Log successful login
    await log_audit(
        session=session,
        user_id=user.id,
        action="login",
        resource="auth",
        request=http_request,
        details={"email": user.email}
    )

    # ... return token ...
```

### 10. Security Headers

Add security headers middleware:

```python
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from starlette.middleware.base import BaseHTTPMiddleware

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["yourdomain.com", "localhost"])
```

---

## Deployment Checklist

### Pre-Deployment

- [ ] All tests passing (backend and frontend)
- [ ] Environment variables configured for production
- [ ] Strong JWT secret generated
- [ ] PostgreSQL password changed from default
- [ ] HTTPS certificate obtained (Let's Encrypt)
- [ ] CORS origins restricted to production domain
- [ ] Rate limiting configured
- [ ] Audit logging enabled
- [ ] Security headers configured

### Database

- [ ] PostgreSQL users table created
- [ ] PostgreSQL api_keys table created
- [ ] PostgreSQL sessions table created
- [ ] PostgreSQL audit_logs table created
- [ ] Database backups configured
- [ ] Connection pooling configured

### Services

- [ ] Auth service running on port 8008
- [ ] Auth service accessible from frontend
- [ ] Health check endpoint responding
- [ ] Logging configured
- [ ] Error monitoring setup (Sentry, etc.)

### Frontend

- [ ] API base URL updated to production
- [ ] Token storage secure (httpOnly cookies in production)
- [ ] All auth flows tested end-to-end
- [ ] Protected routes working
- [ ] Settings page functional

### Monitoring

- [ ] Failed login attempts tracked
- [ ] Token generation/validation logged
- [ ] API response times monitored
- [ ] Error rates monitored
- [ ] Disk space monitored (logs)

---

## Next Steps

1. **Implement the frontend pages** from Part 1
2. **Set up PostgreSQL** with correct password
3. **Run all tests** to verify functionality
4. **Add rate limiting** to prevent abuse
5. **Configure HTTPS** for production
6. **Set up monitoring** for security events

For questions or issues, refer to:
- FastAPI Security: https://fastapi.tiangolo.com/tutorial/security/
- Next.js Authentication: https://nextjs.org/docs/authentication
- OWASP Top 10: https://owasp.org/www-project-top-ten/
