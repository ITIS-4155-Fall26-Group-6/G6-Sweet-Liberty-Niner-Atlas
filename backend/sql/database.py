from sqlalchemy import create_engine, inspect, select, delete, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base
import os
from datetime import datetime
from typing import Annotated
from sqlalchemy.orm import Session
from fastapi import Depends, HTTPException

import sql.models
from sql.validation import AccountValidation, CalendarObjectValidation, ResourceValidation

from sql.security import hash_password, verify_password
from auth import create_token, validate_token
from eventscrapper import fetch_all_events

from eventlocation import getCoordinates
import time

DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'niner_atlasDB.db')
DATABASE_URL = f"sqlite:///{os.path.join(os.path.dirname(os.path.abspath(__file__)), 'niner_atlasDB.db')}"
engine = create_engine(DATABASE_URL);


Local_session = sessionmaker(bind=engine, autoflush=False)

Base = declarative_base()


def ensure_calendar_location_columns():
    """Add nullable location fields to calendar tables created by older versions."""
    existing_columns = {
        column["name"] for column in inspect(engine).get_columns("calendar_objects")
    }

    with engine.begin() as connection:
        for column_name in ("latitude", "longitude"):
            if column_name not in existing_columns:
                connection.execute(
                    text(f"ALTER TABLE calendar_objects ADD COLUMN {column_name} FLOAT")
                )


def get_db():
    db = Local_session()
    try:
        yield db
    finally:
        db.close()
        
db_dependency = Annotated[Session, Depends(get_db)]


# ----- functions for navigating the database -----

def CreateAccount(user: AccountValidation, db: Session):
    query = select(sql.models.Accounts).where(
        (sql.models.Accounts.username == user.username) | 
        (sql.models.Accounts.email == user.email)
    )
    existing_user = db.execute(query).scalar_one_or_none()
    
    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Username or email already exists."
        )

    #encryption from security.py
    hashed_pw = hash_password(user.password)
        
    new_user = sql.models.Accounts(
        username=user.username,
        email=user.email,
        password=hashed_pw
        )


    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {
        'message' : 'User was created successfully'
    }
        
def FindUser(username: str, db: Session):
    query = select(sql.models.Accounts).where(sql.models.Accounts.username == username)
    result = db.execute(query)
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user

def LoginCredentials(username: str, password: str, db: Session):
    user = FindUser(username, db)

    # takes ecrypted password, decrypts it, and checks against the one the user entered
    if not verify_password(password, user.password):
        raise HTTPException(status_code=401, detail="The Username or Password is incorrect")

    token = create_token({'sub': user.username})

    return {
        'message' : 'Login Successful', 
        'access_token' : token,
        'token_type' : 'bearer',
        'username' : user.username
    }

def GetProfile(username, db, payload):
    auth_user = payload.get('sub')
    if auth_user != username:
        raise HTTPException(status_code=403, detail="Access denied!")

    user = FindUser(username, db)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    return {
        "username": user.username,
        "email": user.email
    }

def CreateCalendarObject(owner_id: int, item: CalendarObjectValidation, db: Session):
    # confirm the owner exists before attaching a row to them
    owner = db.get(sql.models.Accounts, owner_id)
    if owner is None:
        raise HTTPException(status_code=404, detail="User not found")

    lat, lon = getCoordinates(item.place)
    
    new_object = sql.models.Calendar_Object(
        name=item.name,
        start_time=item.start_time,
        end_time=item.end_time,
        place=item.place,
        latitude=lat,
        longitude=lon,
        info=item.info,
        type=item.type,
        owner_id=owner_id
    )

    db.add(new_object)
    db.commit()
    db.refresh(new_object)
    return new_object

def GetCalendarObjectById(object_id: int, db: Session):
    query = select(sql.models.Calendar_Object).where(sql.models.Calendar_Object.id == object_id)
    result = db.execute(query)
    calendar_object = result.scalar_one_or_none()
    if calendar_object is None:
        raise HTTPException(status_code=404, detail="Calendar object not found")
    return calendar_object

def GetCalendarObjectsByUser(owner_id: int, db: Session):
    query = select(sql.models.Calendar_Object).where(sql.models.Calendar_Object.owner_id == owner_id)
    result = db.execute(query)
    return result.scalars().all()

def GetCalendarObjectsByMonth(owner_id: int, db: Session):
    current_month = datetime.today().month
    if current_month == 12:
        startOfThisMonth = datetime(datetime.today().year, current_month, 1)
        startOfNextMonth = datetime(datetime.today().year + 1, 1, 1)
    else:
        startOfThisMonth = datetime(datetime.today().year, current_month, 1)
        startOfNextMonth = datetime(datetime.today().year, current_month + 1, 1)
    
    query = select(sql.models.Calendar_Object).where(sql.models.Calendar_Object.owner_id == owner_id, sql.models.Calendar_Object.start_time < startOfNextMonth, sql.models.Calendar_Object.start_time >= startOfThisMonth)
    result = db.execute(query)
    return result.scalars().all()


def updateCalendarObjectById(owner_id: int, object_id: int, item: CalendarObjectValidation, db: db_dependency):
    query = select(sql.models.Calendar_Object).where(sql.models.Calendar_Object.owner_id == owner_id, sql.models.Calendar_Object.id == object_id)
    result = db.execute(query).scalar_one_or_none()

    if not result:
        raise HTTPException(status_code=404, detail="Calendar object not found")

    if item.place and item.place != result.place:
        lat, lon = getCoordinates(item.place)
        result.latitude = lat
        result.longitude = lon
        result.place = item.place

    result.name = item.name or result.name
    result.start_time = item.start_time or result.start_time
    result.end_time = item.end_time or result.end_time
    result.info = item.info or result.info
    result.type = item.type or result.type

    db.add(result)
    db.commit()
    db.refresh(result)
    return result
    
def deleteCalendarObjectById(owner_id: int, object_id: int, db: Session):
    query = select(sql.models.Calendar_Object).where(sql.models.Calendar_Object.owner_id == owner_id, sql.models.Calendar_Object.id == object_id)
    result = db.execute(query).scalar_one_or_none()
    if not result:
        raise HTTPException(status_code=404, detail="Calendar object not found")

    if result.name and result.start_time:
        deleted_event_query = select(sql.models.DeletedCalendarEvent).where(
            sql.models.DeletedCalendarEvent.owner_id == owner_id,
            sql.models.DeletedCalendarEvent.name == result.name,
            sql.models.DeletedCalendarEvent.start_time == result.start_time,
        )
        deleted_event = db.execute(deleted_event_query).scalar_one_or_none()
        if deleted_event is None:
            db.add(
                sql.models.DeletedCalendarEvent(
                    owner_id=owner_id,
                    name=result.name,
                    start_time=result.start_time,
                )
            )

    db.delete(result)
    db.commit()
    return result.name

def addFavoriteResource(owner_id: int, item: ResourceValidation , db: Session):
    owner = db.get(sql.models.Accounts, owner_id)
    if owner is None:
        raise HTTPException(status_code=404, detail="User not found")

    resource = sql.models.Resource(
        name=item.name,
        owner_id=owner_id
    )

    db.add(resource)
    db.commit()
    db.refresh(resource)
    return resource

def getFavoriteResources(owner_id: int, db: Session):
    owner = db.get(sql.models.Accounts, owner_id)
    if owner is None:
        raise HTTPException(status_code=404, detail="User not found")

    query = select(sql.models.Resource).where(sql.models.Resource.owner_id == owner_id)
    result = db.execute(query)
    return result.scalars().all()

def deleteFavoriteResourceById(owner_id: int, object_name: str, db:Session):
    query = select(sql.models.Resource).where(sql.models.Resource.owner_id == owner_id, sql.models.Resource.name == object_name)
    result = db.execute(query).scalar_one_or_none()
    if not result:
        raise HTTPException(status_code=404, detail="Resource object not found")

    db.delete(result)
    db.commit()
    return result.name