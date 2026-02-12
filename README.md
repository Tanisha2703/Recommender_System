# Optimized Recommender System

## Overview
This project is an end-to-end personalized recommender system using Python, PostgreSQL, and Scikit-learn. It includes:
- **ETL Pipeline**: Automated data ingestion.
- **Model**: Collaborative Filtering using Matrix Factorization.
- **Analytics**: SQL-based insights for BI dashboards.
- **API**: FastAPI endpoints for serving recommendations.

## Setup Instructions

### Prerequisites
- Python 3.9+
- PostgreSQL
- Power BI (for dashboard)

### Installation
1.  Clone the repository.
2.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```
3.  Set up environment variables in `.env`:
    ```ini
    DB_HOST=localhost
    DB_NAME=recommender_db
    DB_USER=postgres
    DB_PASSWORD=yourpassword
    ```

### Database Setup
1.  Create the database:
    ```sql
    CREATE DATABASE recommender_db;
    ```
2.  Run the schema script:
    ```bash
    psql -U postgres -d recommender_db -f database/schema.sql
    ```

### Running the App
1.  Start the API:
    ```bash
    uvicorn api.main:app --reload
    ```

## Power BI Dashboard
The Power BI report file (`dashboard.pbix`) is located in the `dashboard/` folder.

To view it:
1.  Install **Power BI Desktop**.
2.  Open `dashboard/dashboard.pbix`.
3.  Ensure your local PostgreSQL database is running.

**Screenshot:**
![Dashboard Screenshot](dashboard/screenshot.png)
