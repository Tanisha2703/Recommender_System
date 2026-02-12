from database.connection import engine
from sqlalchemy import text

def init_views():
    print("Initializing BI Views...")
    try:
        with open('database/views.sql', 'r') as file:
            sql_script = file.read()
        
        with engine.connect() as conn:
            # Split by semicolon to execute statement by statement
            statements = sql_script.split(';')
            for statement in statements:
                if statement.strip():
                    conn.execute(text(statement))
            conn.commit()
        print("BI Views initialized successfully.")
    except Exception as e:
        print(f"Error initializing views: {e}")

if __name__ == "__main__":
    init_views()
