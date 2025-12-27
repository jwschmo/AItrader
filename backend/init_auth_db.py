#!/usr/bin/env python3
"""
Initialize authentication database tables.
"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from shared.models.base import Base
from shared.models.user import User, APIKey, Session
from shared.utils.database import postgres_async_engine


async def init_auth_tables():
    """Create all authentication tables."""
    print("Creating authentication tables...")

    async with postgres_async_engine.begin() as conn:
        # Create all tables defined in Base metadata
        await conn.run_sync(Base.metadata.create_all)

    print("✓ Authentication tables created successfully!")
    print("\nTables created:")
    print("  - users")
    print("  - api_keys")
    print("  - sessions")


if __name__ == "__main__":
    asyncio.run(init_auth_tables())
