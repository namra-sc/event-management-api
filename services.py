"""Business logic for the Event Management app.

Services return None when a record does not exist. The routes turn that into a 404.
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models import Event
from schemas import EventCreate


# ---------- Events ----------

async def create_event(db: AsyncSession, data: EventCreate):
    """Save a new event.

    Input: db - active session; data - validated event fields.
    Output: the saved Event with its id.
    Why: keeps the insert logic out of the routes.
    """
    event = Event(**data.model_dump())
    db.add(event)
    await db.commit()
    return event


async def get_events(db: AsyncSession):
    """Fetch all events.

    Input: db - active session.
    Output: list of Event objects.
    Why: powers the "list events" endpoint.
    """
    result = await db.scalars(select(Event).order_by(Event.id))
    return result.all()


async def get_event(db: AsyncSession, event_id: int):
    """Fetch one event.

    Input: db - active session; event_id - id to find.
    Output: the Event, or None if it does not exist.
    Why: also used to check that an event exists.
    """
    return await db.get(Event, event_id)


async def update_event(db: AsyncSession, event_id: int, data: EventCreate):
    """Replace the details of an event.

    Input: db - active session; event_id - event to change; data - new values.
    Output: the updated Event, or None if it does not exist.
    Why: single place for the update logic.
    """
    event = await get_event(db, event_id)
    if event is None:
        return None

    for key, value in data.model_dump().items():
        setattr(event, key, value)
    await db.commit()
    return event


async def delete_event(db: AsyncSession, event_id: int):
    """Delete an event.

    Input: db - active session; event_id - event to delete.
    Output: the deleted Event, or None if it does not exist.
    Why: single place for the delete logic.
    """
    event = await get_event(db, event_id)
    if event is None:
        return None

    await db.delete(event)
    await db.commit()
    return event
