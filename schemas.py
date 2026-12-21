"""Pydantic schemas (request/response shapes) for the Event Management API."""

from datetime import date

from pydantic import BaseModel, ConfigDict, Field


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
