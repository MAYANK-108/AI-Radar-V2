import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base,sessionmaker

load_dotenv()

Database_URL = os.getenv("DATABASE_URL")
if not Database_URL:
    db_username = os.getenv("DB_USER")
    db_pswd = os.getenv("password")
    db_port = os.getenv("port")
    db_host = os.getenv("host")
    db_name = os.getenv("database_name")
    Database_URL = f"postgresql://{db_username}:{db_pswd}@{db_host}:{db_port}/{db_name}"
elif Database_URL.startswith("postgres://"):
    Database_URL = Database_URL.replace("postgres://", "postgresql://", 1)

engine = create_engine(Database_URL, pool_pre_ping=True)

SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close() 