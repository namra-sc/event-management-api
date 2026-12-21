"""HTTP endpoints. Each one calls a function in services.py and handles errors."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

import schemas
import services
from db import get_db

events_router = APIRouter(prefix="/events", tags=["events"])

# Shown in Swagger next to the endpoints that can return these errors
NOT_FOUND = {404: {"description": "Event or registration does not exist"}}


# ---------- Events ----------

@events_router.post("", response_model=schemas.Event, status_code=201)
async def create_event(event: schemas.EventCreate, db: AsyncSession = Depends(get_db)):
    """Create a new event."""
    return await services.create_event(db, event)


@events_router.get("", response_model=list[schemas.Event])
async def get_all_events(db: AsyncSession = Depends(get_db)):
    """List events."""
    return await services.get_events(db)


@events_router.get("/{id}", response_model=schemas.Event, responses=NOT_FOUND)
async def get_event_by_id(id: int, db: AsyncSession = Depends(get_db)):
    """Get a single event."""
    event = await services.get_event(db, id)
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")
    return event


@events_router.put("/{id}", response_model=schemas.Event, responses=NOT_FOUND)
async def update_event(id: int, event: schemas.EventCreate, db: AsyncSession = Depends(get_db)):
    """Update an event."""
    updated = await services.update_event(db, id, event)
    if updated is None:
        raise HTTPException(status_code=404, detail="Event not found")
    return updated


@events_router.delete("/{id}", status_code=204, responses=NOT_FOUND)
async def delete_event(id: int, db: AsyncSession = Depends(get_db)):
    """Delete an event."""
    if await services.delete_event(db, id) is None:
        raise HTTPException(status_code=404, detail="Event not found")
