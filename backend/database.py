import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv

load_dotenv()

# Railway provides DATABASE_URL as one string
# Locally you use individual DB_HOST, DB_PORT, etc.
DATABASE_URL = os.getenv("DATABASE_URL")

if DATABASE_URL:
    # Railway's URL starts with postgres:// but SQLAlchemy needs postgresql+psycopg://
    DB_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)
else:
    # Local development using individual variables
    DB_URL = (
        f"postgresql+psycopg://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
        f"@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
    )

engine = create_engine(DB_URL, echo=False)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def verify_connection():
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    print("✅ DB connection OK")