from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from sqlalchemy_utils import database_exists, create_database

from app.core.config import DATABASE_URL

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    if not database_exists(engine.url):
        create_database(engine.url)
        print("Da tao database moi.")

    from app.models import document  # noqa: F401

    Base.metadata.create_all(bind=engine)
    print("Da khoi tao cac bang trong database.")
