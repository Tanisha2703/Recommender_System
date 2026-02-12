from database.connection import engine
from sqlalchemy import text

def init_db():
    print("Initializing database schema...")
    try:
        with open('database/schema.sql', 'r') as file:
            schema_sql = file.read()
        
        with engine.connect() as conn:
            # Execute the entire script at once if possible, or split by command
            # PostgreSQL driver often handles multiple statements
            conn.execute(text(schema_sql))
            conn.commit()
        print("Database schema initialized successfully.")
    except Exception as e:
        print(f"Error initializing database: {e}")

if __name__ == "__main__":
    init_db()
