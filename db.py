"""Database configuration for the Event Management app.

Reads the connection URL from the .env file and creates the async engine,
the session factory and the base class for all models.
"""

import os  # used to read environment variables

from dotenv import load_dotenv  # loads the .env file into environment variables
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base

load_dotenv()

SQLALCHEMY_DATABASE_URL = os.getenv("SQLALCHEMY_DATABASE_URL")

engine = create_async_engine(SQLALCHEMY_DATABASE_URL)  # manages the DB connections

# expire_on_commit=False: objects stay readable after commit without another query
SessionLocal = async_sessionmaker(bind=engine, expire_on_commit=False)

Base = declarative_base()  # parent class for all ORM models


async def get_db():
    """Provide a database session for one request.

    Input: none (used through Depends(get_db)).
    Output: yields an AsyncSession.
    Why: every request gets its own session, and it is closed even on errors.
    """
    async with SessionLocal() as db:
        yield db


async def create_table():
    """Create the tables of all models.

    Input: none.
    Output: none (existing tables are left untouched).
    Why: sets up the database on startup so we don't create tables by hand.
    """
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)  # create_all is a sync function
