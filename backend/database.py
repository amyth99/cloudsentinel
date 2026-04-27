import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv

# Loads variables from your .env file into the environment
load_dotenv()

# Build the database connection string from your .env variables
DB_URL = (
    f"postgresql+psycopg://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
    f"@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
)

# Create the database engine (the actual connection)
engine = create_engine(DB_URL, echo=False)

# SessionLocal is a factory for creating database sessions
SessionLocal = sessionmaker(bind=engine)

# Base class for ORM models (used later)
Base = declarative_base()

# This function gives each API request its own database session
# and closes it when the request is done
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Quick test to confirm database is reachable
def verify_connection():
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    print("✅ DB connection OK")