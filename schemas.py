"""Pydantic schemas (request/response shapes) for the Event Management API."""

from datetime import date

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class EventBase(BaseModel):
    """Fields shared by every event schema."""

    model_config = ConfigDict(str_strip_whitespace=True)  # a title of only spaces counts as empty

    title: str = Field(min_length=1)
    description: str | None = None
    event_date: date
    location: str = Field(min_length=1)
    capacity: int = Field(gt=0, le=100000)


class EventCreate(EventBase):
    """Request body for creating or updating an event (no id, the database makes it)."""


class Event(EventBase):
    """Event returned by the API."""

    id: int

    model_config = ConfigDict(from_attributes=True)  # allows reading data from ORM objects


class RegistrationCreate(BaseModel):
    """Request body for registering an employee."""

    model_config = ConfigDict(str_strip_whitespace=True)

    employee_name: str = Field(min_length=1)
    employee_email: EmailStr


class Registration(RegistrationCreate):
    """Registration returned by the API."""

    id: int
    event_id: int

    model_config = ConfigDict(from_attributes=True)
