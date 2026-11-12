import os
from pathlib import Path
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, text


# Locate the .env file in the project root.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(ENV_FILE)


# Read database configuration from environment variables.
DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")


# Fail early if required configuration is missing.
required_settings = {
    "DB_HOST": DB_HOST,
    "DB_PORT": DB_PORT,
    "DB_NAME": DB_NAME,
    "DB_USER": DB_USER,
    "DB_PASSWORD": DB_PASSWORD,
}

missing_settings = [
    name for name, value in required_settings.items() if not value
]

if missing_settings:
    raise RuntimeError(
        f"Missing database configuration: {', '.join(missing_settings)}"
    )


# Build the connection URL safely, including passwords with special characters.
database_url = URL.create(
    drivername="postgresql+psycopg",
    username=DB_USER,
    password=DB_PASSWORD,
    host=DB_HOST,
    port=int(DB_PORT),
    database=DB_NAME,
)


# Create the SQLAlchemy engine.
engine = create_engine(
    database_url,
    pool_pre_ping=True,
)


def test_connection():
    """Check whether the application can connect to PostgreSQL."""
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
