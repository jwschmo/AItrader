import Link from 'next/link'

export default function Home() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center p-24">
      <div className="max-w-5xl w-full">
        <div className="text-center mb-16">
          <h1 className="text-6xl font-bold mb-4 bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent">
            HedgeFundFlow
          </h1>
          <p className="text-xl text-muted-foreground">
            Institutional-Grade Options Trading Platform
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 mb-12">
          <FeatureCard
            title="Macro Engine"
            description="Real-time VIX complex analysis and volatility regime classification"
            href="/macro"
            icon="📊"
          />
          <FeatureCard
            title="Sector Rotation"
            description="RRG analysis for 11 SPDR sectors with momentum tracking"
            href="/rrg"
            icon="🔄"
          />
          <FeatureCard
            title="Vol Surface"
            description="IV Rank, skew detection, and volatility surface modeling"
            href="/volsurface"
            icon="📈"
          />
          <FeatureCard
            title="Trade Constructor"
            description="Automated options strategy generation and recommendations"
            href="/trades"
            icon="🎯"
          />
          <FeatureCard
            title="Risk Engine"
            description="Portfolio VaR monitoring and compliance checks"
            href="/risk"
            icon="🛡️"
          />
          <FeatureCard
            title="Backtesting"
            description="Historical simulation and strategy performance analysis"
            href="/backtest"
            icon="⏮️"
          />
        </div>

        <div className="text-center">
          <div className="inline-flex items-center gap-4">
            <Link
              href="/dashboard"
              className="px-6 py-3 bg-primary text-primary-foreground rounded-lg font-semibold hover:opacity-90 transition-opacity"
            >
              Go to Dashboard
            </Link>
            <Link
              href="/api/docs"
              className="px-6 py-3 border border-border rounded-lg font-semibold hover:bg-accent transition-colors"
            >
              API Documentation
            </Link>
          </div>
        </div>
      </div>
    </main>
  )
}

function FeatureCard({
  title,
  description,
  href,
  icon,
}: {
  title: string
  description: string
  href: string
  icon: string
}) {
  return (
    <Link
      href={href}
      className="block p-6 border border-border rounded-lg hover:border-primary transition-colors bg-card"
    >
      <div className="text-4xl mb-4">{icon}</div>
      <h3 className="text-xl font-semibold mb-2">{title}</h3>
      <p className="text-sm text-muted-foreground">{description}</p>
    </Link>
  )
}
