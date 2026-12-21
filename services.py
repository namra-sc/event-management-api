"""Business logic for the Event Management app.

Services return None when a record does not exist. The routes turn that into a 404.
A broken business rule raises ValueError, which becomes a 409.
"""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models import Event, Registration
from schemas import EventCreate, RegistrationCreate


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
    Why: also stops the capacity from going below the current registrations (ValueError).
    """
    event = await db.get(Event, event_id, with_for_update=True)  # lock, see create_registration
    if event is None:
        return None
    if data.capacity < await count_registrations(db, event_id):
        raise ValueError("Capacity is below the number of registrations")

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


# ---------- Registrations ----------

async def count_registrations(db: AsyncSession, event_id: int):
    """Count the registrations of an event.

    Input: db - active session; event_id - event to count for.
    Output: number of registrations (int).
    Why: needed for the capacity rule when registering and when updating an event.
    """
    return await db.scalar(
        select(func.count()).select_from(Registration).where(Registration.event_id == event_id)
    )


async def create_registration(db: AsyncSession, event_id: int, data: RegistrationCreate):
    """Register an employee for an event.

    Input: db - active session; event_id - event to join; data - employee details.
    Output: the saved Registration, or None if the event does not exist.
    Why: enforces the duplicate and capacity rules (ValueError if one is broken).
    """
    # The lock makes a second request wait, so two people cannot take the last place together
    event = await db.get(Event, event_id, with_for_update=True)
    if event is None:
        return None

    email = data.employee_email.lower()  # Sara@x.com and sara@x.com are the same person
    duplicate = await db.scalar(
        select(Registration).where(
            Registration.event_id == event_id, Registration.employee_email == email
        )
    )
    if duplicate:
        raise ValueError("Employee is already registered for this event")
    if await count_registrations(db, event_id) >= event.capacity:
        raise ValueError("Event is full")

    registration = Registration(
        event_id=event_id, employee_name=data.employee_name, employee_email=email
    )
    db.add(registration)
    await db.commit()  # also releases the lock
    return registration


async def get_registrations(db: AsyncSession, event_id: int):
    """Fetch the registrations of an event.

    Input: db - active session; event_id - event to look up.
    Output: list of Registration objects, or None if the event does not exist.
    Why: lets organisers see who is attending.
    """
    if await get_event(db, event_id) is None:
        return None
    result = await db.scalars(
        select(Registration).where(Registration.event_id == event_id).order_by(Registration.id)
    )
    return result.all()


async def delete_registration(db: AsyncSession, registration_id: int):
    """Cancel a registration.

    Input: db - active session; registration_id - registration to cancel.
    Output: the deleted Registration, or None if it does not exist.
    Why: frees the place for someone else.
    """
    registration = await db.get(Registration, registration_id)
    if registration is None:
        return None

    await db.delete(registration)
    await db.commit()
    return registration
