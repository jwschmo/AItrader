"""
Celery tasks for Macro Engine.
"""
import uuid
from datetime import datetime, timedelta

from sqlalchemy import select

from shared.celery_app import celery_app
from shared.models.market_data import VIXComplexData
from shared.utils import get_timescale_session

from .analyzers import VIXAnalyzer


@celery_app.task(name="services.macro-engine.tasks.classify_regime_task")
async def classify_regime_task() -> dict:
    """
    Classify current volatility regime based on latest VIX complex data.

    Returns:
        Task result dictionary
    """
    job_id = str(uuid.uuid4())
    started_at = datetime.utcnow()

    async with get_timescale_session() as session:
        try:
            # Get latest VIX complex data
            stmt = select(VIXComplexData).order_by(VIXComplexData.timestamp.desc()).limit(1)
            result = await session.execute(stmt)
            latest_vix = result.scalar_one_or_none()

            if not latest_vix:
                return {
                    "job_id": job_id,
                    "status": "no_data",
                    "message": "No VIX data available for analysis",
                }

            # Get historical VIX for change calculations
            hist_start = datetime.utcnow() - timedelta(days=30)
            hist_stmt = (
                select(VIXComplexData.vix)
                .where(VIXComplexData.timestamp >= hist_start)
                .order_by(VIXComplexData.timestamp.desc())
            )
            hist_result = await session.execute(hist_stmt)
            vix_history = [row[0] for row in hist_result.fetchall() if row[0]]

            # Perform analysis
            analyzer = VIXAnalyzer()
            analysis = analyzer.analyze(
                vix=latest_vix.vix,
                vvix=latest_vix.vvix,
                vix9d=latest_vix.vix9d,
                vix3m=latest_vix.vix3m,
                spy_realized_vol=latest_vix.spy_realized_vol,
                vix_history=vix_history,
            )

            # Store regime classification
            from shared.models.market_data import VolatilityRegime

            regime = VolatilityRegime(
                timestamp=analysis.timestamp,
                regime=analysis.regime.value,
                regime_score=analysis.regime_score,
                vix=analysis.vix,
                vvix=analysis.vvix or 0,
                vix9d=analysis.vix9d,
                vix3m=analysis.vix3m,
                term_structure=analysis.term_structure.value,
                term_spread=analysis.term_spread,
                vrp=analysis.vrp,
                spy_realized_vol=analysis.spy_realized_vol,
                vix_change_1d=analysis.vix_change_1d,
                vix_change_5d=analysis.vix_change_5d,
                vix_change_20d=analysis.vix_change_20d,
            )

            session.add(regime)
            await session.commit()

            # Generate trading signal
            signal = analyzer.get_trading_signal(analysis)

            completed_at = datetime.utcnow()
            duration = (completed_at - started_at).total_seconds()

            return {
                "job_id": job_id,
                "status": "completed",
                "regime": analysis.regime.value,
                "regime_score": analysis.regime_score,
                "vix": analysis.vix,
                "signal": signal,
                "duration": duration,
            }

        except Exception as e:
            return {
                "job_id": job_id,
                "status": "failed",
                "error": str(e),
            }
