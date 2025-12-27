/**
 * Type definitions for HedgeFundFlow frontend
 */

// Volatility Regime Types
export type RegimeType = 'Complacent' | 'Normal' | 'Elevated' | 'Crisis'

export interface VolatilityRegime {
  regime: RegimeType
  vix: number
  vvix: number
  vix9d: number
  vix3m: number
  termStructure: 'Contango' | 'Backwardation'
  vrp: number
  timestamp: string
}

// RRG Types
export type RRGQuadrant = 'Leading' | 'Improving' | 'Lagging' | 'Weakening'

export interface SectorData {
  ticker: string
  name: string
  relativeStrength: number
  momentum: number
  quadrant: RRGQuadrant
  position: { x: number; y: number }
}

export interface RRGData {
  sectors: SectorData[]
  timestamp: string
}

// Volatility Surface Types
export interface IVRankData {
  ticker: string
  currentIV: number
  ivRank: number
  iv52WeekHigh: number
  iv52WeekLow: number
  realizedVol: number
  ivDiff: number
}

export interface SkewData {
  ticker: string
  putCallSkew: number
  skew25Delta: number
  skew10Delta: number
  timestamp: string
}

// Trade Types
export type StrategyType =
  | 'Iron Condor'
  | 'Credit Spread'
  | 'Debit Spread'
  | 'Calendar Spread'
  | 'Straddle'
  | 'Strangle'

export interface TradeRecommendation {
  id: string
  ticker: string
  strategy: StrategyType
  legs: TradeLeg[]
  maxProfit: number
  maxLoss: number
  breakevens: number[]
  pop: number // Probability of Profit
  expectedValue: number
  allocation: number
  reasoning: string
  timestamp: string
}

export interface TradeLeg {
  type: 'call' | 'put'
  action: 'buy' | 'sell'
  strike: number
  expiration: string
  quantity: number
  premium: number
}

// Risk Types
export interface PortfolioRisk {
  totalValue: number
  var95: number
  var99: number
  maxDrawdown: number
  sharpeRatio: number
  exposureByector: Record<string, number>
  correlationMatrix: number[][]
  timestamp: string
}

// API Response Types
export interface ApiResponse<T = any> {
  success: boolean
  message?: string
  data?: T
  errors?: string[]
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

// User & Auth Types
export interface User {
  id: string
  email: string
  name: string
  role: 'trader' | 'quant' | 'compliance' | 'admin'
  createdAt: string
}

export interface AuthTokens {
  accessToken: string
  refreshToken: string
  expiresIn: number
}
