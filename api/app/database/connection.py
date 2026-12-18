from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.config import settings


# Create the database engine we are not connecting to the DB here
engine = create_engine(
    settings.DATABASE_URL
)


# Create a session factory
SessionLocal = sessionmaker(
    autocommit=False, # explicitly call db.commit()
    autoflush=False, # sql alchemy won't flush pending changes unless we call
    bind=engine # connect the factory to the engine
)


# Base class for all database models
Base = declarative_base() # all models will inherit from base therfore recognizing models as database tables
def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()