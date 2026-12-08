from sql.database import Base
from sqlalchemy import Column, Integer, String, Float, Boolean, ForeignKey, DateTime, UniqueConstraint
from sqlalchemy.orm import relationship
from datetime import datetime

class Accounts(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), index=True, unique=True)
    email = Column(String(50), index=True, unique=True)
    password = Column(String(255), nullable=False, index=True)

    # relationships
    calendar_objects = relationship("Calendar_Object", back_populates="owner",cascade="all, delete-orphan")
    ics_urls = relationship("ICS_URL", back_populates="owner", cascade="all, delete-orphan")

    favorite_resources = relationship("Resource", back_populates="owner",cascade="all, delete-orphan")

class Resource(Base):
    __tablename__ = "favorite_resources"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), index=True)

    owner_id = Column(Integer, ForeignKey("users.id"))
    owner = relationship("Accounts", back_populates="favorite_resources")

class Calendar_Object(Base):
    __tablename__ = "calendar_objects"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), index=True)
    start_time = Column(DateTime, index=True)
    end_time = Column(DateTime, index=True)
    place = Column(String(50), index=True, nullable=True)

    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)

    info = Column(String(255), nullable=False)
    type = Column(String(25), index=True)

    owner_id = Column(Integer, ForeignKey("users.id"))
    owner = relationship("Accounts", back_populates="calendar_objects")

class ICS_URL(Base):
    __tablename__ = "ics_urls"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), index=True)
    url = Column(String(2048), index=True, nullable=False)

    owner_id = Column(Integer, ForeignKey("users.id"))
    owner = relationship("Accounts", back_populates="ics_urls")


class DeletedCalendarEvent(Base):
    __tablename__ = "deleted_calendar_events"
    __table_args__ = (
        UniqueConstraint("owner_id", "name", "start_time", name="uq_deleted_calendar_event"),
    )

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), nullable=False)
    start_time = Column(DateTime, nullable=False)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)

class FeedCalendarEvent(Base):
    __tablename__ = "feed_calendar_events"
    __table_args__ = (
        UniqueConstraint("feed_id", "calendar_object_id", name="uq_feed_calendar_event"),
    )

    id = Column(Integer, primary_key=True, index=True)
    feed_id = Column(Integer, ForeignKey("ics_urls.id"), nullable=False, index=True)
    calendar_object_id = Column(Integer, ForeignKey("calendar_objects.id"), nullable=False, index=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)