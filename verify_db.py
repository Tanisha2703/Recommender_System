from database.connection import engine
from sqlalchemy import text

def verify_data():
    print("Verifying data load...")
    with engine.connect() as conn:
        users_count = conn.execute(text("SELECT COUNT(*) FROM users")).scalar()
        movies_count = conn.execute(text("SELECT COUNT(*) FROM movies")).scalar()
        ratings_count = conn.execute(text("SELECT COUNT(*) FROM ratings")).scalar()
        
    print(f"Users: {users_count}")
    print(f"Movies: {movies_count}")
    print(f"Ratings: {ratings_count}")
    
    if users_count > 0 and movies_count > 0 and ratings_count > 0:
        print("Verification SUCCESS: Data loaded.")
    else:
        print("Verification FAILED: Tables are empty.")

if __name__ == "__main__":
    verify_data()
