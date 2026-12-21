"""FastAPI entry point for the Event Management app.

Run with: uvicorn main:app --reload
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from db import create_table, engine
from routes import auth_router, events_router, registrations_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create missing tables on startup and close DB connections on shutdown."""
    await create_table()
    yield
    await engine.dispose()


app = FastAPI(title="Corporate Event Management API", lifespan=lifespan)
app.include_router(auth_router)
app.include_router(events_router)
app.include_router(registrations_router)
