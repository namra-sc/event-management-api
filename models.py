"""Database models (ORM tables) for the Event Management app."""

from sqlalchemy import Column, Date, ForeignKey, Integer, String, UniqueConstraint

from db import Base


class Event(Base):
    """ORM model for the "events" table; one instance is one event."""

    __tablename__ = "events"
    id = Column(Integer, primary_key=True)
    title = Column(String, nullable=False)
    description = Column(String)
    event_date = Column(Date, nullable=False)
    location = Column(String, nullable=False)
    capacity = Column(Integer, nullable=False)  


class Registration(Base):
    """ORM model for the "registrations" table; one instance is one employee's place."""

    __tablename__ = "registrations"
    __table_args__ = (UniqueConstraint("event_id", "employee_email"),)  
    id = Column(Integer, primary_key=True)
    event_id = Column(Integer, ForeignKey("events.id", ondelete="CASCADE"), nullable=False)
    employee_name = Column(String, nullable=False)
    employee_email = Column(String, nullable=False)


class User(Base):
    """ORM model for the "users" table; one instance is one login account."""

    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True, nullable=False)
    hashed_password = Column(String, nullable=False) 
