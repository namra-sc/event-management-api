"""HTTP endpoints. Each one calls a function in services.py and handles errors."""

import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

import schemas
import services
from db import get_db

auth_router = APIRouter(prefix="/auth", tags=["auth"])
events_router = APIRouter(prefix="/events", tags=["events"])

# Reads the token from the request header and adds the Authorize button to Swagger
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

# Shown in Swagger next to the endpoints that can return these errors
UNAUTHORIZED = {401: {"description": "Authentication required or invalid token"}}
NOT_FOUND = {404: {"description": "Event or registration does not exist"}}
CONFLICT = {409: {"description": "Duplicate record or capacity reached"}}


async def get_current_user(token: str = Depends(oauth2_scheme), db: AsyncSession = Depends(get_db)):
    """Return the logged-in user, or a 401 error if the token is not valid."""
    user = await services.get_user_by_token(db, token)
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


# ---------- Authentication ----------

@auth_router.post("/signup", response_model=schemas.User, status_code=201, responses=CONFLICT)
async def signup(user: schemas.UserCreate, db: AsyncSession = Depends(get_db)):
    """Create an account."""
    try:
        return await services.create_user(db, user)
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))


@auth_router.post("/login", response_model=schemas.Token, responses=UNAUTHORIZED)
async def login(form: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):
    """Log in and get an access token. Enter the email as username."""
    token = await services.login(db, form.username, form.password)
    if token is None:
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    return {"access_token": token}


# ---------- Events ----------

@events_router.post(
    "",
    response_model=schemas.Event,
    status_code=201,
    dependencies=[Depends(get_current_user)],
    responses=UNAUTHORIZED,
)
async def create_event(event: schemas.EventCreate, db: AsyncSession = Depends(get_db)):
    """Create a new event (login required)."""
    return await services.create_event(db, event)


@events_router.get("", response_model=list[schemas.Event])
async def get_all_events(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    title: str | None = None,
    date: datetime.date | None = None,
    db: AsyncSession = Depends(get_db),
):
    """List events, optionally filtered by title and date."""
    return await services.get_events(db, skip, limit, title, date)


@events_router.get("/{id}", response_model=schemas.Event, responses=NOT_FOUND)
async def get_event_by_id(id: int, db: AsyncSession = Depends(get_db)):
    """Get a single event."""
    event = await services.get_event(db, id)
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")
    return event


@events_router.put(
    "/{id}",
    response_model=schemas.Event,
    dependencies=[Depends(get_current_user)],
    responses=UNAUTHORIZED | NOT_FOUND | CONFLICT,
)
async def update_event(id: int, event: schemas.EventCreate, db: AsyncSession = Depends(get_db)):
    """Update an event (login required)."""
    try:
        updated = await services.update_event(db, id, event)
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))
    if updated is None:
        raise HTTPException(status_code=404, detail="Event not found")
    return updated


@events_router.delete(
    "/{id}",
    status_code=204,
    dependencies=[Depends(get_current_user)],
    responses=UNAUTHORIZED | NOT_FOUND,
)
async def delete_event(id: int, db: AsyncSession = Depends(get_db)):
    """Delete an event (login required)."""
    if await services.delete_event(db, id) is None:
        raise HTTPException(status_code=404, detail="Event not found")


# ---------- Registrations ----------

# Every registration endpoint needs login because they show or change employee data
registrations_router = APIRouter(
    tags=["registrations"], dependencies=[Depends(get_current_user)], responses=UNAUTHORIZED
)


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
async def get_event_registrations(
    id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """List the registrations of an event."""
    registrations = await services.get_registrations(db, id, skip, limit)
    if registrations is None:
        raise HTTPException(status_code=404, detail="Event not found")
    return registrations


@registrations_router.delete("/registrations/{id}", status_code=204, responses=NOT_FOUND)
async def cancel_registration(id: int, db: AsyncSession = Depends(get_db)):
    """Cancel a registration."""
    if await services.delete_registration(db, id) is None:
        raise HTTPException(status_code=404, detail="Registration not found")
