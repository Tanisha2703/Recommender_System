"""
Application configuration management using Pydantic Settings.
Follows 12-factor app principles for configuration.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, PostgresDsn
from typing import Optional
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings with validation."""
    
    # Application
    app_name: str = "Movie Recommender System"
    app_version: str = "1.0.0"
    debug: bool = Field(default=False, description="Debug mode")
    environment: str = Field(default="development", description="Environment: development, staging, production")
    
    # API Configuration
    api_host: str = Field(default="0.0.0.0", description="API host")
    api_port: int = Field(default=8000, description="API port")
    api_prefix: str = Field(default="/api/v1", description="API route prefix")
    
    # Database Configuration
    db_host: str = Field(default="localhost", description="Database host")
    db_port: int = Field(default=5432, description="Database port")
    db_name: str = Field(default="recommender_db", description="Database name")
    db_user: str = Field(default="postgres", description="Database user")
    db_password: str = Field(default="password", description="Database password")
    db_pool_size: int = Field(default=5, description="Database connection pool size")
    db_max_overflow: int = Field(default=10, description="Max overflow connections")
    
    # Model Configuration
    model_path: str = Field(default="models/svd_model.pkl", description="Path to trained model")
    n_components: int = Field(default=20, description="SVD latent factors")
    min_ratings_per_user: int = Field(default=5, description="Minimum ratings per user for training")
    min_ratings_per_movie: int = Field(default=5, description="Minimum ratings per movie for training")
    
    # Recommendation Configuration
    default_top_k: int = Field(default=10, description="Default number of recommendations")
    max_top_k: int = Field(default=100, description="Maximum number of recommendations")
    
    # Logging
    log_level: str = Field(default="INFO", description="Logging level")
    log_format: str = Field(default="json", description="Log format: json or text")
    
    # CORS
    cors_origins: list[str] = Field(
        default=["http://localhost:3000", "http://localhost:8080"],
        description="Allowed CORS origins"
    )
    
    # MLflow (optional)
    mlflow_tracking_uri: Optional[str] = Field(default=None, description="MLflow tracking URI")
    mlflow_experiment_name: str = Field(default="movie-recommender", description="MLflow experiment name")
    
    mlflow_experiment_name: str = Field(default="movie-recommender", description="MLflow experiment name")
    
    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False,
        extra="ignore"
    )
    
    @property
    def database_url(self) -> str:
        """Construct database URL."""
        from urllib.parse import quote_plus
        encoded_password = quote_plus(self.db_password)
        return f"postgresql://{self.db_user}:{encoded_password}@{self.db_host}:{self.db_port}/{self.db_name}"
    
    @property
    def async_database_url(self) -> str:
        """Construct async database URL."""
        from urllib.parse import quote_plus
        encoded_password = quote_plus(self.db_password)
        return f"postgresql+asyncpg://{self.db_user}:{encoded_password}@{self.db_host}:{self.db_port}/{self.db_name}"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
