"""HTTP endpoints. Each one calls a function in services.py and handles errors."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

import schemas
import services
from db import get_db

events_router = APIRouter(prefix="/events", tags=["events"])
registrations_router = APIRouter(tags=["registrations"])

# Shown in Swagger next to the endpoints that can return these errors
NOT_FOUND = {404: {"description": "Event or registration does not exist"}}
CONFLICT = {409: {"description": "Duplicate registration or capacity reached"}}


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


@events_router.put("/{id}", response_model=schemas.Event, responses=NOT_FOUND | CONFLICT)
async def update_event(id: int, event: schemas.EventCreate, db: AsyncSession = Depends(get_db)):
    """Update an event."""
    try:
        updated = await services.update_event(db, id, event)
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))
    if updated is None:
        raise HTTPException(status_code=404, detail="Event not found")
    return updated


@events_router.delete("/{id}", status_code=204, responses=NOT_FOUND)
async def delete_event(id: int, db: AsyncSession = Depends(get_db)):
    """Delete an event."""
    if await services.delete_event(db, id) is None:
        raise HTTPException(status_code=404, detail="Event not found")


# ---------- Registrations ----------

@registrations_router.post(
    "/events/{id}/registrations",
    response_model=schemas.Registration,
    status_code=201,
    responses=NOT_FOUND | CONFLICT,
)
async def register_for_event(
    id: int, registration: schemas.RegistrationCreate, db: AsyncSession = Depends(get_db)
):
    """Register an employee for an event."""
    try:
        created = await services.create_registration(db, id, registration)
    except ValueError as error:  # a business rule was broken
        raise HTTPException(status_code=409, detail=str(error))
    if created is None:
        raise HTTPException(status_code=404, detail="Event not found")
    return created


@registrations_router.get(
    "/events/{id}/registrations", response_model=list[schemas.Registration], responses=NOT_FOUND
)
async def get_event_registrations(id: int, db: AsyncSession = Depends(get_db)):
    """List the registrations of an event."""
    registrations = await services.get_registrations(db, id)
    if registrations is None:
        raise HTTPException(status_code=404, detail="Event not found")
    return registrations


@registrations_router.delete("/registrations/{id}", status_code=204, responses=NOT_FOUND)
async def cancel_registration(id: int, db: AsyncSession = Depends(get_db)):
    """Cancel a registration."""
    if await services.delete_registration(db, id) is None:
        raise HTTPException(status_code=404, detail="Registration not found")
