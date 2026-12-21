"""Business logic for the Event Management app.

Services return None when a record does not exist. The routes turn that into a 404.
A broken business rule raises ValueError, which becomes a 409.
"""

import os
from datetime import date, datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from models import Event, Registration, User
from schemas import EventCreate, RegistrationCreate, UserCreate

SECRET_KEY = os.environ["SECRET_KEY"]  # signs the tokens; the app stops here if it is missing
ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = 60

password_hash = PasswordHash.recommended()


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


async def get_events(
    db: AsyncSession, skip: int, limit: int, title: str | None, event_date: date | None
):
    """Fetch one page of events.

    Input: db - active session; skip/limit - page; title/event_date - optional filters.
    Output: list of Event objects.
    Why: powers the "list events" endpoint.
    """
    query = select(Event)
    if title:
        query = query.where(Event.title.icontains(title, autoescape=True))  # ignores upper/lower case
    if event_date:
        query = query.where(Event.event_date == event_date)

    result = await db.scalars(query.order_by(Event.id).offset(skip).limit(limit))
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


async def get_registrations(db: AsyncSession, event_id: int, skip: int, limit: int):
    """Fetch one page of registrations of an event.

    Input: db - active session; event_id - event to look up; skip/limit - page.
    Output: list of Registration objects, or None if the event does not exist.
    Why: lets organisers see who is attending.
    """
    if await get_event(db, event_id) is None:
        return None
    result = await db.scalars(
        select(Registration)
        .where(Registration.event_id == event_id)
        .order_by(Registration.id)
        .offset(skip)
        .limit(limit)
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


# ---------- Authentication ----------

async def create_user(db: AsyncSession, data: UserCreate):
    """Create a login account.

    Input: db - active session; data - email and password.
    Output: the saved User (ValueError if the email is taken).
    Why: stores only a hash, so a leaked database does not reveal passwords.
    """
    user = User(email=data.email.lower(), hashed_password=password_hash.hash(data.password))
    db.add(user)
    try:
        await db.commit()
    except IntegrityError:  # the unique email column rejected the row
        raise ValueError("Email is already registered")
    return user


async def login(db: AsyncSession, email: str, password: str):
    """Check the credentials and create a JWT.

    Input: db - active session; email and password from the login form.
    Output: the token (str), or None if the email or password is wrong.
    Why: the token proves who the user is on later requests.
    """
    user = await db.scalar(select(User).where(User.email == email.lower()))
    if user is None or not password_hash.verify(password, user.hashed_password):
        return None

    expires = datetime.now(timezone.utc) + timedelta(minutes=TOKEN_EXPIRE_MINUTES)
    return jwt.encode({"sub": str(user.id), "exp": expires}, SECRET_KEY, algorithm=ALGORITHM)


async def get_user_by_token(db: AsyncSession, token: str):
    """Find the user a token belongs to.

    Input: db - active session; token - JWT from the request header.
    Output: the User, or None if the token is invalid or expired.
    Why: used to protect endpoints.
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])  # checks signature and expiry
    except jwt.InvalidTokenError:
        return None
    return await db.get(User, int(payload["sub"]))
