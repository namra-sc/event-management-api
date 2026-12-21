"""Database models (ORM tables) for the Event Management app."""

from sqlalchemy import Column, Date, Integer, String

from db import Base


class Event(Base):
    """ORM model for the "events" table; one instance is one event."""

    __tablename__ = "events"
    id = Column(Integer, primary_key=True)
    title = Column(String, nullable=False)
    description = Column(String)
    event_date = Column(Date, nullable=False)
    location = Column(String, nullable=False)
    capacity = Column(Integer, nullable=False)  # maximum number of attendees
