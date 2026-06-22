import os
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# Standard database URL using the verified local PostgreSQL configurations
DATABASE_URL = os.getenv(
    "DATABASE_URL", 
    "postgresql://postgres:postgres@localhost:1704/auth_module"
)

Base = declarative_base()

try:
    print(f"Connecting to database at {DATABASE_URL}...")
    engine = create_engine(DATABASE_URL)
    # Test connection
    with engine.connect() as conn:
        print("Successfully connected to PostgreSQL database!")
except Exception as e:
    print(f"Failed to connect to PostgreSQL: {e}. Falling back to SQLite.")
    sqlite_url = "sqlite:///./auth_module.db"
    engine = create_engine(sqlite_url, connect_args={"check_same_thread": False})
    print(f"Using SQLite database: {sqlite_url}")

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
