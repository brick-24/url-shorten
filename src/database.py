from fastapi import HTTPException, Request
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker

from .config import DATABASE_URL


if not DATABASE_URL:
    raise ValueError("DATABASE_URL not set in environment")

engine = create_engine(DATABASE_URL, pool_pre_ping=True)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


def init_db():
    Base.metadata.create_all(bind=engine)

def warm_db():
    # Skip if the pool already has a warm connection ready
    if getattr(engine.pool, "checkedin", lambda: 0)() > 0:
        return
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        # Exiting `with` automatically returns the live connection to engine.pool
    except Exception:
        pass

def get_public_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_db(request: Request):
    if "user" not in request.session:
        raise HTTPException(status_code=401, detail="Login required")

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
