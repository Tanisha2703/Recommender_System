"""
Complete setup script for the recommender system.
Runs all necessary initialization steps.
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from database.connection import check_db_connection, engine
from sqlalchemy import text
from config import get_settings
from utils.logger import setup_logging, get_logger
import subprocess

settings = get_settings()
setup_logging(level=settings.log_level, format_type=settings.log_format)
logger = get_logger("setup")


def run_sql_file(filepath: str):
    """Execute SQL file."""
    logger.info(f"Running SQL file: {filepath}")
    with open(filepath, 'r') as f:
        sql = f.read()
    
    with engine.connect() as conn:
        # Split by semicolon and execute each statement
        for statement in sql.split(';'):
            statement = statement.strip()
            if statement:
                conn.execute(text(statement))
        conn.commit()
    
    logger.info(f"Completed: {filepath}")


def main():
    """Run complete setup."""
    logger.info("=" * 60)
    logger.info("Starting Movie Recommender System Setup")
    logger.info("=" * 60)
    
    # Step 1: Check database connection
    logger.info("\n[1/5] Checking database connection...")
    if not check_db_connection():
        logger.error("Database connection failed. Please check your configuration.")
        return False
    logger.info("✓ Database connection successful")
    
    # Step 2: Create schema
    logger.info("\n[2/5] Creating database schema...")
    try:
        run_sql_file("database/schema.sql")
        logger.info("✓ Schema created successfully")
    except Exception as e:
        logger.error(f"Schema creation failed: {str(e)}")
        return False
    
    # Step 3: Load data
    logger.info("\n[3/5] Loading data from CSV files...")
    try:
        from etl.ingest_data import load_data
        load_data()
        logger.info("✓ Data loaded successfully")
    except Exception as e:
        logger.error(f"Data loading failed: {str(e)}")
        return False
    
    # Step 4: Create views
    logger.info("\n[4/5] Creating database views...")
    try:
        run_sql_file("database/views.sql")
        logger.info("✓ Views created successfully")
    except Exception as e:
        logger.error(f"View creation failed: {str(e)}")
        return False
    
    # Step 5: Train model
    logger.info("\n[5/5] Training recommendation model...")
    try:
        from models.train_model import train_model
        train_model()
        logger.info("✓ Model trained successfully")
    except Exception as e:
        logger.error(f"Model training failed: {str(e)}")
        return False
    
    logger.info("\n" + "=" * 60)
    logger.info("Setup completed successfully!")
    logger.info("=" * 60)
    logger.info("\nYou can now start the API server:")
    logger.info(f"  python -m uvicorn api.main:app --host {settings.api_host} --port {settings.api_port}")
    logger.info(f"\nAPI documentation will be available at:")
    logger.info(f"  http://{settings.api_host}:{settings.api_port}{settings.api_prefix}/docs")
    
    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
