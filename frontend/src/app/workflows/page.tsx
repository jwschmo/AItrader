'use client'

import { useState } from 'react'
import Link from 'next/link'

interface WorkflowStep {
  id: string
  title: string
  description: string
  dashboard: string
  action: string
  output: string
  completed: boolean
}

interface Workflow {
  id: string
  name: string
  description: string
  duration: string
  frequency: string
  icon: string
  steps: WorkflowStep[]
  status: 'not_started' | 'in_progress' | 'completed'
  lastRun?: Date
  category: 'daily' | 'trading' | 'review' | 'planning'
}

export default function WorkflowsPage() {
  const [workflows, setWorkflows] = useState<Workflow[]>([
    {
      id: 'daily_premarket',
      name: 'Daily Pre-Market Analysis',
      description: 'Systematic market analysis and strategy preparation before trading day',
      duration: '15-20 minutes',
      frequency: 'Daily, before market open',
      icon: '🌅',
      category: 'daily',
      status: 'not_started',
      steps: [
        {
          id: 'market_regime',
          title: 'Check Market Regime',
          description: 'Review VIX level, volatility regime, and market bias',
          dashboard: '/macro',
          action: 'Analyze VIX complex, term structure, and regime classification',
          output: 'Market context (regime, VIX level, bias)',
          completed: false,
        },
        {
          id: 'sector_rotation',
          title: 'Sector Rotation Analysis',
          description: 'Identify leading/lagging sectors and momentum trends',
          dashboard: '/rrg',
          action: 'Review RRG quadrants and sector rankings',
          output: 'Sector watchlist (top 5 sectors with RS ratios)',
          completed: false,
        },
        {
          id: 'strategy_selection',
          title: 'Generate Trading Strategies',
          description: 'Create options strategies appropriate for current market regime',
          dashboard: '/trades',
          action: 'Generate Iron Condor, Calendar Spread, or Butterfly strategies',
          output: '3-5 candidate strategies with Greeks and P&L profiles',
          completed: false,
        },
        {
          id: 'risk_allocation',
          title: 'Set Risk Limits',
          description: 'Define position sizes and risk budget for the day',
          dashboard: '/risk',
          action: 'Calculate VaR budget, set position size limits, check compliance',
          output: 'Risk parameters (daily VaR limit, max position size)',
          completed: false,
        },
      ],
    },
    {
      id: 'ai_execution',
      name: 'AI-Assisted Trade Execution',
      description: 'Execute trades using AI agents with human oversight and validation',
      duration: '10-30 minutes per trade',
      frequency: 'During 10 AM - 12 PM trading window',
      icon: '🤖',
      category: 'trading',
      status: 'not_started',
      steps: [
        {
          id: 'export_context',
          title: 'Export Analysis Context',
          description: 'Package market analysis for AI agents',
          dashboard: '/ai-trader',
          action: 'Export market regime, sector rankings, and risk parameters',
          output: 'Context JSON for OptionsTrader AI agents',
          completed: false,
        },
        {
          id: 'ai_signals',
          title: 'Generate AI Signals',
          description: 'AI agents analyze market and propose trades',
          dashboard: '/ai-trader',
          action: 'OptionsTrader AI agents generate trade signals using context',
          output: 'AI-generated trade signals with confidence scores',
          completed: false,
        },
        {
          id: 'human_review',
          title: 'Review & Approve Signals',
          description: 'Human validates AI recommendations against analysis',
          dashboard: '/ai-trader',
          action: 'Review AI signals, check against SwingTrader analysis, approve/reject',
          output: 'Approved trade list',
          completed: false,
        },
        {
          id: 'auto_execute',
          title: 'Execute Orders',
          description: 'Automated order execution via Interactive Brokers',
          dashboard: '/ai-trader',
          action: 'Route approved orders, monitor fills, track Greeks',
          output: 'Live positions with real-time P&L',
          completed: false,
        },
      ],
    },
    {
      id: 'post_trade',
      name: 'Post-Trade Review & Learning',
      description: 'Analyze trade performance and extract lessons for improvement',
      duration: '20-30 minutes',
      frequency: 'End of day or after closing positions',
      icon: '📊',
      category: 'review',
      status: 'not_started',
      steps: [
        {
          id: 'performance_analysis',
          title: 'Performance Analysis',
          description: 'Backtest actual strategy and measure results',
          dashboard: '/backtest',
          action: 'Run backtest on executed strategy, compare actual vs expected',
          output: 'Performance metrics (Sharpe, win rate, P&L attribution)',
          completed: false,
        },
        {
          id: 'ai_reflection',
          title: 'AI Trade Reflection',
          description: 'AI agents analyze what worked and what didn\'t',
          dashboard: '/ai-trader',
          action: 'AI Reflection Agent analyzes outcome, updates learning',
          output: 'Lessons learned, updated agent parameters',
          completed: false,
        },
        {
          id: 'risk_attribution',
          title: 'Risk Attribution',
          description: 'Measure P&L sources and Greeks contribution',
          dashboard: '/risk',
          action: 'Analyze P&L attribution, review Greeks impact, check compliance',
          output: 'Risk report with attribution breakdown',
          completed: false,
        },
        {
          id: 'strategy_adjustment',
          title: 'Adjust Strategy Parameters',
          description: 'Update playbook based on results',
          dashboard: '',
          action: 'Modify strategy parameters, update risk limits, refine AI weights',
          output: 'Updated trading playbook',
          completed: false,
        },
      ],
    },
    {
      id: 'weekly_planning',
      name: 'Weekly Strategy Planning',
      description: 'Plan and prepare trading strategies for the upcoming week',
      duration: '45-60 minutes',
      frequency: 'Weekend or Sunday evening',
      icon: '📅',
      category: 'planning',
      status: 'not_started',
      steps: [
        {
          id: 'weekly_review',
          title: 'Weekly Market Review',
          description: 'Analyze trends and patterns from past week',
          dashboard: '/macro',
          action: 'Review 5-day VIX trend, sector rotation patterns, volatility changes',
          output: 'Weekly market outlook and trend analysis',
          completed: false,
        },
        {
          id: 'strategy_backtest',
          title: 'Strategy Backtesting',
          description: 'Test top strategies on historical data',
          dashboard: '/backtest',
          action: 'Backtest top 3 strategies over past week, compare performance',
          output: 'Strategy ranking with expected returns',
          completed: false,
        },
        {
          id: 'capital_allocation',
          title: 'Capital Allocation',
          description: 'Set risk budgets and allocate capital',
          dashboard: '/risk',
          action: 'Set weekly VaR limits, allocate capital to strategies, define drawdown tolerance',
          output: 'Capital allocation plan for the week',
          completed: false,
        },
        {
          id: 'ai_configuration',
          title: 'Configure AI Agents',
          description: 'Update AI agent parameters for upcoming week',
          dashboard: '/ai-trader',
          action: 'Update agent parameters, set confidence thresholds, adjust position sizing',
          output: 'Configured AI system ready for trading',
          completed: false,
        },
      ],
    },
  ])

  const [selectedWorkflow, setSelectedWorkflow] = useState<Workflow | null>(null)
  const [currentStepIndex, setCurrentStepIndex] = useState(0)
  const [viewMode, setViewMode] = useState<'grid' | 'list'>('grid')

  const startWorkflow = (workflow: Workflow) => {
    const updatedWorkflow = { ...workflow, status: 'in_progress' as const }
    setSelectedWorkflow(updatedWorkflow)
    setCurrentStepIndex(0)
  }

  const completeStep = (stepIndex: number) => {
    if (!selectedWorkflow) return

    const updatedSteps = [...selectedWorkflow.steps]
    updatedSteps[stepIndex].completed = true

    const updatedWorkflow = { ...selectedWorkflow, steps: updatedSteps }
    setSelectedWorkflow(updatedWorkflow)

    // Auto-advance to next step
    if (stepIndex < updatedSteps.length - 1) {
      setCurrentStepIndex(stepIndex + 1)
    } else {
      // All steps complete
      updatedWorkflow.status = 'completed'
      updatedWorkflow.lastRun = new Date()
      setSelectedWorkflow(updatedWorkflow)
    }

    // Update workflows list
    setWorkflows(
      workflows.map((w) => (w.id === updatedWorkflow.id ? updatedWorkflow : w))
    )
  }

  const resetWorkflow = () => {
    if (!selectedWorkflow) return

    const resetWorkflow = {
      ...selectedWorkflow,
      status: 'not_started' as const,
      steps: selectedWorkflow.steps.map(step => ({ ...step, completed: false }))
    }

    setWorkflows(
      workflows.map((w) => (w.id === resetWorkflow.id ? resetWorkflow : w))
    )
    setSelectedWorkflow(null)
    setCurrentStepIndex(0)
  }

  // Calculate overall stats
  const totalWorkflows = workflows.length
  const completedWorkflows = workflows.filter(w => w.status === 'completed').length
  const inProgressWorkflows = workflows.filter(w => w.status === 'in_progress').length
  const completionRate = totalWorkflows > 0 ? Math.round((completedWorkflows / totalWorkflows) * 100) : 0

  if (selectedWorkflow) {
    const currentStep = selectedWorkflow.steps[currentStepIndex]
    const completedSteps = selectedWorkflow.steps.filter((s) => s.completed).length
    const progress = (completedSteps / selectedWorkflow.steps.length) * 100

    return (
      <div className="min-h-screen p-8 bg-gradient-to-br from-background via-background to-accent/5">
        <div className="max-w-5xl mx-auto">
          {/* Header */}
          <div className="mb-8">
            <button
              onClick={() => setSelectedWorkflow(null)}
              className="mb-4 text-sm text-muted-foreground hover:text-foreground flex items-center gap-2 transition-colors"
            >
              ← Back to Workflows
            </button>
            <div className="flex items-center gap-4 mb-4">
              <div className="text-5xl">{selectedWorkflow.icon}</div>
              <div>
                <h1 className="text-4xl font-bold mb-2">{selectedWorkflow.name}</h1>
                <p className="text-muted-foreground">{selectedWorkflow.description}</p>
              </div>
            </div>
          </div>

          {/* Progress Bar */}
          <div className="bg-card border border-border rounded-lg p-6 mb-8 shadow-lg">
            <div className="flex items-center justify-between mb-2">
              <span className="text-sm font-medium">Overall Progress</span>
              <span className="text-sm text-muted-foreground">
                {completedSteps} of {selectedWorkflow.steps.length} steps completed
              </span>
            </div>
            <div className="w-full h-3 bg-accent rounded-full overflow-hidden">
              <div
                className="h-full bg-gradient-to-r from-blue-500 to-purple-600 transition-all duration-500"
                style={{ width: `${progress}%` }}
              />
            </div>
            <div className="mt-4 flex items-center justify-between text-sm">
              <span className="flex items-center gap-2">
                <span className="text-muted-foreground">Duration:</span>
                <span className="font-medium">{selectedWorkflow.duration}</span>
              </span>
              <span className="flex items-center gap-2">
                <span className="text-muted-foreground">Frequency:</span>
                <span className="font-medium">{selectedWorkflow.frequency}</span>
              </span>
            </div>
          </div>

          {/* Current Step */}
          <div className="bg-card border border-primary/50 rounded-lg p-8 mb-8 shadow-xl">
            <div className="flex items-start justify-between mb-4">
              <div>
                <div className="text-sm text-primary font-semibold mb-1">
                  STEP {currentStepIndex + 1} OF {selectedWorkflow.steps.length}
                </div>
                <h2 className="text-3xl font-bold mb-2">{currentStep.title}</h2>
                <p className="text-muted-foreground">{currentStep.description}</p>
              </div>
              {currentStep.completed && (
                <span className="px-4 py-2 bg-green-500/20 text-green-500 rounded-full text-sm font-medium flex items-center gap-2">
                  ✓ Complete
                </span>
              )}
            </div>

            <div className="space-y-4 mb-6 bg-accent/30 rounded-lg p-4">
              <div>
                <div className="text-sm font-semibold mb-1 text-primary">Action Required:</div>
                <p className="text-sm">{currentStep.action}</p>
              </div>
              <div>
                <div className="text-sm font-semibold mb-1 text-primary">Expected Output:</div>
                <p className="text-sm">{currentStep.output}</p>
              </div>
              {currentStep.dashboard && (
                <div>
                  <div className="text-sm font-semibold mb-2 text-primary">Dashboard:</div>
                  <Link
                    href={currentStep.dashboard}
                    target="_blank"
                    className="inline-flex items-center gap-2 px-6 py-3 bg-gradient-to-r from-blue-600 to-purple-600 text-white rounded-lg hover:from-blue-700 hover:to-purple-700 transition-all shadow-lg font-semibold"
                  >
                    Open {currentStep.dashboard} →
                  </Link>
                </div>
              )}
            </div>

            {!currentStep.completed && (
              <button
                onClick={() => completeStep(currentStepIndex)}
                className="w-full px-6 py-4 bg-gradient-to-r from-green-600 to-emerald-600 text-white rounded-lg hover:from-green-700 hover:to-emerald-700 transition-all font-semibold shadow-lg text-lg"
              >
                ✓ Mark Complete & Continue
              </button>
            )}
          </div>

          {/* All Steps Overview */}
          <div className="bg-card border border-border rounded-lg p-6 shadow-lg">
            <h3 className="text-xl font-semibold mb-4">All Steps</h3>
            <div className="space-y-3">
              {selectedWorkflow.steps.map((step, idx) => (
                <div
                  key={step.id}
                  className={`p-4 rounded-lg border transition-all cursor-pointer ${
                    idx === currentStepIndex
                      ? 'border-primary bg-primary/10 shadow-md'
                      : step.completed
                      ? 'border-green-500/30 bg-green-500/5'
                      : 'border-border hover:border-border/60'
                  }`}
                  onClick={() => setCurrentStepIndex(idx)}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <div
                        className={`w-10 h-10 rounded-full flex items-center justify-center text-sm font-semibold shadow-md ${
                          step.completed
                            ? 'bg-green-500 text-white'
                            : idx === currentStepIndex
                            ? 'bg-primary text-primary-foreground'
                            : 'bg-accent text-muted-foreground'
                        }`}
                      >
                        {step.completed ? '✓' : idx + 1}
                      </div>
                      <div>
                        <div className="font-medium">{step.title}</div>
                        <div className="text-sm text-muted-foreground">{step.description}</div>
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>

            {selectedWorkflow.status === 'completed' && (
              <div className="mt-6 p-6 bg-gradient-to-r from-green-500/10 to-emerald-500/10 border border-green-500/20 rounded-lg shadow-md">
                <div className="flex items-center justify-between">
                  <div>
                    <div className="text-green-500 font-semibold mb-1 text-lg flex items-center gap-2">
                      🎉 Workflow Complete!
                    </div>
                    <div className="text-sm text-muted-foreground">
                      All steps have been completed successfully. Great work!
                    </div>
                  </div>
                  <button
                    onClick={resetWorkflow}
                    className="px-6 py-3 bg-accent hover:bg-accent/80 rounded-lg text-sm font-medium transition-colors shadow-md"
                  >
                    Start New Run
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    )
  }

  const getCategoryColor = (category: string) => {
    switch (category) {
      case 'daily': return 'from-blue-500/10 to-cyan-500/10 border-blue-500/20'
      case 'trading': return 'from-purple-500/10 to-pink-500/10 border-purple-500/20'
      case 'review': return 'from-green-500/10 to-emerald-500/10 border-green-500/20'
      case 'planning': return 'from-orange-500/10 to-amber-500/10 border-orange-500/20'
      default: return 'from-gray-500/10 to-slate-500/10 border-gray-500/20'
    }
  }

  return (
    <div className="min-h-screen p-8 bg-gradient-to-br from-background via-background to-accent/5">
      <div className="max-w-7xl mx-auto">
        {/* Header with Stats */}
        <div className="mb-8">
          <div className="flex items-center justify-between mb-6">
            <div>
              <h1 className="text-5xl font-bold mb-2 bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent">
                Trading Workflows
              </h1>
              <p className="text-lg text-muted-foreground">
                Systematic, repeatable processes from analysis to execution
              </p>
            </div>
            <div className="flex gap-2">
              <button
                onClick={() => setViewMode('grid')}
                className={`px-4 py-2 rounded-lg transition-all ${
                  viewMode === 'grid'
                    ? 'bg-primary text-primary-foreground shadow-lg'
                    : 'bg-card border border-border hover:border-primary'
                }`}
              >
                Grid
              </button>
              <button
                onClick={() => setViewMode('list')}
                className={`px-4 py-2 rounded-lg transition-all ${
                  viewMode === 'list'
                    ? 'bg-primary text-primary-foreground shadow-lg'
                    : 'bg-card border border-border hover:border-primary'
                }`}
              >
                List
              </button>
            </div>
          </div>

          {/* Stats Cards */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
            <div className="bg-gradient-to-br from-blue-500/10 to-blue-600/10 border border-blue-500/20 rounded-lg p-6 shadow-lg">
              <div className="text-3xl font-bold text-blue-600">{totalWorkflows}</div>
              <div className="text-sm text-muted-foreground mt-1">Total Workflows</div>
            </div>
            <div className="bg-gradient-to-br from-green-500/10 to-green-600/10 border border-green-500/20 rounded-lg p-6 shadow-lg">
              <div className="text-3xl font-bold text-green-600">{completedWorkflows}</div>
              <div className="text-sm text-muted-foreground mt-1">Completed Today</div>
            </div>
            <div className="bg-gradient-to-br from-purple-500/10 to-purple-600/10 border border-purple-500/20 rounded-lg p-6 shadow-lg">
              <div className="text-3xl font-bold text-purple-600">{inProgressWorkflows}</div>
              <div className="text-sm text-muted-foreground mt-1">In Progress</div>
            </div>
            <div className="bg-gradient-to-br from-orange-500/10 to-orange-600/10 border border-orange-500/20 rounded-lg p-6 shadow-lg">
              <div className="text-3xl font-bold text-orange-600">{completionRate}%</div>
              <div className="text-sm text-muted-foreground mt-1">Completion Rate</div>
            </div>
          </div>
        </div>

        {/* Workflows Grid/List */}
        <div className={viewMode === 'grid' ? 'grid grid-cols-1 md:grid-cols-2 gap-6' : 'space-y-4'}>
          {workflows.map((workflow) => (
            <div
              key={workflow.id}
              className={`bg-gradient-to-br ${getCategoryColor(workflow.category)} rounded-lg p-6 hover:shadow-xl transition-all duration-300 cursor-pointer group border`}
              onClick={() => startWorkflow(workflow)}
            >
              <div className="flex items-start justify-between mb-4">
                <div className="text-6xl group-hover:scale-110 transition-transform">{workflow.icon}</div>
                <span
                  className={`px-3 py-1 rounded-full text-xs font-medium shadow-md ${
                    workflow.status === 'completed'
                      ? 'bg-green-500 text-white'
                      : workflow.status === 'in_progress'
                      ? 'bg-blue-500 text-white'
                      : 'bg-accent text-muted-foreground'
                  }`}
                >
                  {workflow.status === 'completed'
                    ? '✓ Completed'
                    : workflow.status === 'in_progress'
                    ? '⟳ In Progress'
                    : 'Not Started'}
                </span>
              </div>

              <h2 className="text-2xl font-semibold mb-2 group-hover:text-primary transition-colors">
                {workflow.name}
              </h2>
              <p className="text-muted-foreground mb-4 line-clamp-2">{workflow.description}</p>

              <div className="space-y-2 mb-6">
                <div className="flex items-center gap-2 text-sm">
                  <span className="text-muted-foreground">⏱️</span>
                  <span className="font-medium">{workflow.duration}</span>
                </div>
                <div className="flex items-center gap-2 text-sm">
                  <span className="text-muted-foreground">📆</span>
                  <span className="font-medium">{workflow.frequency}</span>
                </div>
                <div className="flex items-center gap-2 text-sm">
                  <span className="text-muted-foreground">📝</span>
                  <span className="font-medium">{workflow.steps.length} steps</span>
                  <span className="text-muted-foreground">•</span>
                  <span className="text-primary capitalize">{workflow.category}</span>
                </div>
                {workflow.lastRun && (
                  <div className="flex items-center gap-2 text-sm">
                    <span className="text-muted-foreground">🕐</span>
                    <span className="text-muted-foreground">{workflow.lastRun.toLocaleString()}</span>
                  </div>
                )}
              </div>

              <button
                className="w-full px-6 py-3 bg-gradient-to-r from-primary to-primary/80 text-primary-foreground rounded-lg hover:shadow-lg transition-all font-semibold group-hover:from-primary/90 group-hover:to-primary"
              >
                {workflow.status === 'in_progress' ? 'Continue Workflow →' : 'Start Workflow →'}
              </button>
            </div>
          ))}
        </div>

        {/* System Integration Info */}
        <div className="mt-12 bg-gradient-to-r from-blue-500/10 via-purple-500/10 to-pink-500/10 border border-blue-500/20 rounded-lg p-8 shadow-xl">
          <div className="flex items-start gap-4 mb-4">
            <div className="text-4xl">🔗</div>
            <div>
              <h2 className="text-2xl font-semibold mb-2">System Integration</h2>
              <p className="text-muted-foreground mb-4">
                These workflows seamlessly integrate <strong className="text-blue-600">SwingTrader</strong> analytics with{' '}
                <strong className="text-purple-600">OptionsTrader</strong> AI execution
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mt-6">
            <div className="bg-card/50 border border-border rounded-lg p-4">
              <div className="font-semibold mb-2 text-blue-600">📊 SwingTrader Provides:</div>
              <ul className="space-y-1 text-sm text-muted-foreground">
                <li>• Market regime classification</li>
                <li>• Sector rotation analysis</li>
                <li>• Options strategy generation</li>
                <li>• Risk validation & compliance</li>
                <li>• Historical backtesting</li>
              </ul>
            </div>
            <div className="bg-card/50 border border-border rounded-lg p-4">
              <div className="font-semibold mb-2 text-purple-600">🤖 OptionsTrader Executes:</div>
              <ul className="space-y-1 text-sm text-muted-foreground">
                <li>• AI-powered trade signals</li>
                <li>• Real-time market analysis</li>
                <li>• Automated order execution</li>
                <li>• Position monitoring</li>
                <li>• Reflective learning</li>
              </ul>
            </div>
          </div>

          <div className="mt-6 p-4 bg-gradient-to-r from-green-500/10 to-emerald-500/10 border border-green-500/20 rounded-lg">
            <div className="font-semibold mb-2 text-green-600">✨ Result:</div>
            <p className="text-sm text-muted-foreground">
              Systematic, repeatable process combining analytical rigor with AI-powered execution speed—all with human oversight at critical decision points.
            </p>
          </div>
        </div>

        {/* Quick Access */}
        <div className="mt-8 grid grid-cols-2 md:grid-cols-4 gap-4">
          <Link
            href="/dashboard"
            className="p-4 bg-card border border-border rounded-lg hover:border-primary transition-all text-center group"
          >
            <div className="text-2xl mb-2 group-hover:scale-110 transition-transform">📊</div>
            <div className="font-semibold text-sm">Dashboard</div>
          </Link>
          <Link
            href="/ai-trader"
            className="p-4 bg-card border border-border rounded-lg hover:border-primary transition-all text-center group"
          >
            <div className="text-2xl mb-2 group-hover:scale-110 transition-transform">🤖</div>
            <div className="font-semibold text-sm">AI Trader</div>
          </Link>
          <Link
            href="/risk"
            className="p-4 bg-card border border-border rounded-lg hover:border-primary transition-all text-center group"
          >
            <div className="text-2xl mb-2 group-hover:scale-110 transition-transform">🛡️</div>
            <div className="font-semibold text-sm">Risk</div>
          </Link>
          <Link
            href="/backtest"
            className="p-4 bg-card border border-border rounded-lg hover:border-primary transition-all text-center group"
          >
            <div className="text-2xl mb-2 group-hover:scale-110 transition-transform">⏮️</div>
            <div className="font-semibold text-sm">Backtest</div>
          </Link>
        </div>
      </div>
    </div>
  )
}
