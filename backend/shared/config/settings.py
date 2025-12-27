"""
Centralized configuration management for HedgeFundFlow backend services.
"""
from functools import lru_cache
from typing import Optional

from pydantic import Field, PostgresDsn, RedisDsn, validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Environment
    environment: str = Field(default="development", description="Environment: development, staging, production")
    debug: bool = Field(default=True, description="Debug mode")
    log_level: str = Field(default="INFO", description="Logging level")

    # PostgreSQL (OLTP)
    postgres_host: str = Field(default="localhost", description="PostgreSQL host")
    postgres_port: int = Field(default=5432, description="PostgreSQL port")
    postgres_db: str = Field(default="hedgefundflow", description="PostgreSQL database")
    postgres_user: str = Field(default="postgres", description="PostgreSQL user")
    postgres_password: str = Field(default="changeme", description="PostgreSQL password")

    # TimescaleDB (Time Series)
    timescale_host: str = Field(default="localhost", description="TimescaleDB host")
    timescale_port: int = Field(default=5433, description="TimescaleDB port")
    timescale_db: str = Field(default="marketdata", description="TimescaleDB database")
    timescale_user: str = Field(default="timescale", description="TimescaleDB user")
    timescale_password: str = Field(default="changeme", description="TimescaleDB password")

    # Redis
    redis_host: str = Field(default="localhost", description="Redis host")
    redis_port: int = Field(default=6379, description="Redis port")
    redis_password: Optional[str] = Field(default=None, description="Redis password")
    redis_db: int = Field(default=0, description="Redis database number")

    # Object Storage (MinIO/S3)
    s3_endpoint: str = Field(default="http://localhost:9000", description="S3 endpoint")
    s3_access_key: str = Field(default="minioadmin", description="S3 access key")
    s3_secret_key: str = Field(default="minioadmin", description="S3 secret key")
    s3_bucket_name: str = Field(default="hedgefundflow", description="S3 bucket name")
    s3_region: str = Field(default="us-east-1", description="S3 region")
    use_ssl: bool = Field(default=False, description="Use SSL for S3")

    # Celery
    celery_broker_url: str = Field(default="redis://localhost:6379/1", description="Celery broker URL")
    celery_result_backend: str = Field(default="redis://localhost:6379/2", description="Celery result backend")

    # Market Data Providers
    polygon_api_key: Optional[str] = Field(default=None, description="Polygon.io API key")
    polygon_base_url: str = Field(default="https://api.polygon.io", description="Polygon.io base URL")

    tradier_api_key: Optional[str] = Field(default=None, description="Tradier API key")
    tradier_base_url: str = Field(default="https://sandbox.tradier.com", description="Tradier base URL")
    tradier_account_id: Optional[str] = Field(default=None, description="Tradier account ID")

    alpha_vantage_api_key: Optional[str] = Field(default=None, description="Alpha Vantage API key")
    yf_enabled: bool = Field(default=True, description="Enable Yahoo Finance")

    # Broker APIs
    ibkr_enabled: bool = Field(default=False, description="Enable IBKR")
    ibkr_host: str = Field(default="localhost", description="IBKR host")
    ibkr_port: int = Field(default=7497, description="IBKR port")
    ibkr_client_id: int = Field(default=1, description="IBKR client ID")
    ibkr_account: Optional[str] = Field(default=None, description="IBKR account")

    alpaca_enabled: bool = Field(default=False, description="Enable Alpaca")
    alpaca_api_key: Optional[str] = Field(default=None, description="Alpaca API key")
    alpaca_secret_key: Optional[str] = Field(default=None, description="Alpaca secret key")
    alpaca_base_url: str = Field(default="https://paper-api.alpaca.markets", description="Alpaca base URL")

    # Authentication & Security
    jwt_secret_key: str = Field(default="your-super-secret-jwt-key-change-this-in-production", description="JWT secret key")
    jwt_algorithm: str = Field(default="HS256", description="JWT algorithm")
    jwt_access_token_expire_minutes: int = Field(default=30, description="JWT access token expiration")
    jwt_refresh_token_expire_days: int = Field(default=7, description="JWT refresh token expiration")

    encryption_key: Optional[str] = Field(default=None, description="Encryption key (base64)")

    # API Configuration
    api_gateway_port: int = Field(default=8000, description="API Gateway port")
    api_gateway_host: str = Field(default="0.0.0.0", description="API Gateway host")
    api_rate_limit: int = Field(default=100, description="API rate limit (requests/min)")

    # Microservices Ports
    macro_engine_port: int = Field(default=8001, description="Macro Engine port")
    rrg_service_port: int = Field(default=8002, description="RRG Service port")
    data_ingestion_port: int = Field(default=8003, description="Data Ingestion port")
    trade_constructor_port: int = Field(default=8004, description="Trade Constructor port")
    risk_engine_port: int = Field(default=8005, description="Risk Engine port")
    volsurface_service_port: int = Field(default=8006, description="Vol Surface Service port")
    backtesting_service_port: int = Field(default=8007, description="Backtesting Service port")
    auth_service_port: int = Field(default=8008, description="Auth Service port")

    # Machine Learning
    ml_model_path: str = Field(default="/app/models/trained", description="ML model path")
    ml_device: str = Field(default="cpu", description="ML device: cpu, cuda, mps")
    torch_home: str = Field(default="/app/models/cache", description="PyTorch cache home")

    # Risk Parameters
    max_position_size_pct: float = Field(default=5.0, description="Max position size %")
    max_sector_exposure_pct: float = Field(default=30.0, description="Max sector exposure %")
    max_portfolio_var: float = Field(default=10000.0, description="Max portfolio VaR")
    max_correlation_threshold: float = Field(default=0.7, description="Max correlation threshold")

    # Volatility Regime Thresholds
    vix_complacent_threshold: float = Field(default=15.0, description="VIX complacent threshold")
    vix_normal_min: float = Field(default=15.0, description="VIX normal min")
    vix_normal_max: float = Field(default=20.0, description="VIX normal max")
    vix_elevated_min: float = Field(default=20.0, description="VIX elevated min")
    vix_elevated_max: float = Field(default=30.0, description="VIX elevated max")
    vix_crisis_threshold: float = Field(default=30.0, description="VIX crisis threshold")

    # Feature Flags
    enable_live_trading: bool = Field(default=False, description="Enable live trading")
    enable_backtesting: bool = Field(default=True, description="Enable backtesting")
    enable_ml_signals: bool = Field(default=True, description="Enable ML signals")
    enable_compliance_checks: bool = Field(default=True, description="Enable compliance checks")
    enable_audit_logging: bool = Field(default=True, description="Enable audit logging")

    @property
    def postgres_url(self) -> str:
        """Construct PostgreSQL connection URL."""
        return f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"

    @property
    def postgres_sync_url(self) -> str:
        """Construct synchronous PostgreSQL connection URL."""
        return f"postgresql://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"

    @property
    def timescale_url(self) -> str:
        """Construct TimescaleDB connection URL."""
        return f"postgresql+asyncpg://{self.timescale_user}:{self.timescale_password}@{self.timescale_host}:{self.timescale_port}/{self.timescale_db}"

    @property
    def redis_url(self) -> str:
        """Construct Redis connection URL."""
        password_part = f":{self.redis_password}@" if self.redis_password else ""
        return f"redis://{password_part}{self.redis_host}:{self.redis_port}/{self.redis_db}"

    @property
    def is_production(self) -> bool:
        """Check if running in production."""
        return self.environment.lower() == "production"

    @property
    def is_development(self) -> bool:
        """Check if running in development."""
        return self.environment.lower() == "development"


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance.

    Returns:
        Settings instance
    """
    return Settings()


# Convenience export
settings = get_settings()
