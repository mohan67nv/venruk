from sqlalchemy import Column, String, Float, Integer, create_engine, Text, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
import datetime
from pathlib import Path
import os

Base = declarative_base()

class DBScan(Base):
    __tablename__ = "scans"

    id = Column(String, primary_key=True)
    project_name = Column(String, index=True)
    timestamp = Column(DateTime(timezone=True), default=lambda ctx: datetime.datetime.now(datetime.timezone.utc))
    duration_seconds = Column(Float)
    files_scanned = Column(Integer)
    lines_scanned = Column(Integer)

class DBFinding(Base):
    __tablename__ = "findings"

    id = Column(String, primary_key=True)
    scan_id = Column(String, index=True)
    finding_id = Column(String)
    title = Column(String)
    description = Column(Text)
    severity = Column(String)
    category = Column(String)
    confidence = Column(String)
    file_path = Column(String)
    start_line = Column(Integer, nullable=True)
    rule_id = Column(String)
    scanner = Column(String)

class DBScore(Base):
    __tablename__ = "scores"

    id = Column(Integer, primary_key=True, autoincrement=True)
    scan_id = Column(String, unique=True)
    security_score = Column(Float)
    quality_score = Column(Float)
    maintainability_score = Column(Float)
    architecture_score = Column(Float)
    overall_score = Column(Float)
    grade = Column(String(2))


from dotenv import load_dotenv

load_dotenv()

# Determine DB URL
DB_PATH = Path(os.getcwd()) / ".codecto" / "enterprise.db"
# If SUPABASE_DB_URL is provided, we'll use that (PostgreSQL), otherwise fallback to local SQLite
DATABASE_URL = os.getenv("SUPABASE_DB_URL", f"sqlite:///{DB_PATH}")

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    import logging
    from sqlalchemy.exc import OperationalError
    
    if "sqlite" in DATABASE_URL:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        
    try:
        Base.metadata.create_all(bind=engine)
    except OperationalError as e:
        logging.error(f"Failed to connect to primary database. If using Supabase, ensure IPv4 is enabled or use the Transaction Pooler connection string. Error: {e}")
        # Could dynamically fallback to SQLite here, but we will just log for now to avoid silent failures.

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
