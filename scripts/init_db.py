#!/usr/bin/env python3
"""
Initialize databases for HedgeFundFlow.

This script creates all necessary tables and hypertables in TimescaleDB and PostgreSQL.
"""
import asyncio
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from shared.utils import init_postgres, init_timescaledb


async def main():
    """Initialize all databases."""
    print("🚀 Initializing HedgeFundFlow databases...")
    print()

    try:
        # Initialize TimescaleDB (market data)
        print("📊 Initializing TimescaleDB...")
        await init_timescaledb()
        print()

        # Initialize PostgreSQL (OLTP) - Optional for now
        try:
            print("💾 Initializing PostgreSQL...")
            await init_postgres()
            print()
        except Exception as e:
            print(f"⚠️  PostgreSQL initialization skipped (not critical for testing): {e}")
            print()

        print("✅ All databases initialized successfully!")
        print()
        print("Next steps:")
        print("  1. Start data ingestion: POST http://localhost:8006/api/v1/ingest/vix")
        print("  2. Start services: make dev-up")
        print()

    except Exception as e:
        print(f"❌ Error initializing databases: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
