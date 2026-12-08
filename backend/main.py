from fastapi import FastAPI, Depends, HTTPException, status, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials
from typing import Annotated
from sqlalchemy.orm import Session
from sqlalchemy import select, delete
from sqlalchemy import select
from datetime import datetime
import logging

# imports from py files
import sql.models
from sql.database import engine, get_db, Base, db_dependency, ensure_calendar_location_columns
from sql.validation import AccountValidation, LoginRequest, CalendarObjectValidation, ResourceValidation
from sql.validation import CalendarImportRequest, CalendarFeedReloadRequest
from sql.database import FindUser, CreateAccount, LoginCredentials, GetProfile, CreateCalendarObject, GetCalendarObjectById, GetCalendarObjectsByUser, deleteCalendarObjectById, updateCalendarObjectById, addFavoriteResource, getFavoriteResources, deleteFavoriteResourceById
from sql.database import GetCalendarObjectsByMonth
from notifications import sendEmail
from ics_import import fetch_ics, parse_ics_events
from auth import validate_token, tokenBlacklist, security, blacklist
from download import buildcsv
# from backend.eventscrapper import fetch_all_events
from eventscrapper import fetch_all_events


app = FastAPI()
Base.metadata.create_all(bind=engine)
ensure_calendar_location_columns()

# Without this, the browser blocks every fetch() call from the frontend
# (different port = different origin) even though the request itself
# would succeed. Only the dev server origins are allowlisted for now.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post('/create_account', status_code=status.HTTP_201_CREATED)
async def CreateAccountHandler(user: AccountValidation, db: db_dependency):
    return CreateAccount(user, db)

@app.get('/users/{username}', status_code=status.HTTP_200_OK)
async def FindUserHandler(username: str, db: db_dependency):
    return FindUser(username, db)

@app.get('/profile/{username}', status_code=status.HTTP_200_OK)
async def GetProfileHandler(db: db_dependency, payload: dict = Depends(validate_token)):
    username = payload.get('sub')
    return GetProfile(username, db, payload)
    
@app.post('/login', status_code=status.HTTP_200_OK)
async def LoginCredentialsHandler(credentials: LoginRequest, db: db_dependency):
    return LoginCredentials(credentials.username, credentials.password, db)

@app.post('/calendar', status_code=status.HTTP_201_CREATED)
async def CreateCalendarObjectHandler(item: CalendarObjectValidation, db: db_dependency,payload: dict = Depends(validate_token)):
    owner = FindUser(payload.get('sub'), db)
    return CreateCalendarObject(owner.id, item, db)

@app.post('/calendar/import', status_code=status.HTTP_200_OK)
def ImportCanvasCalendarHandler(request: CalendarImportRequest, db: db_dependency, payload: dict = Depends(validate_token)):
    """Import a user's Canvas ICS feed into their existing calendar objects."""
    owner = FindUser(payload.get('sub'), db)
    return ImportCanvasFeed(owner.id, request.url, request.client_timezone, db)


def ImportCanvasFeed(owner_id: int, url: str, client_timezone: str, db: Session):
    event_data = parse_ics_events(fetch_ics(url), client_timezone)
    existing_events = GetCalendarObjectsByUser(owner_id, db)
    existing_keys = {(item.name, item.start_time) for item in existing_events}
    deleted_events = db.execute(
        select(sql.models.DeletedCalendarEvent.name, sql.models.DeletedCalendarEvent.start_time)
        .where(sql.models.DeletedCalendarEvent.owner_id == owner_id)
    ).all()
    deleted_keys = set(deleted_events)
    new_events = []
    for event in event_data:
        key = (event["name"], event["start_time"])
        if key in existing_keys or key in deleted_keys:
            continue
        existing_keys.add(key)
        new_events.append(sql.models.Calendar_Object(**event, owner_id=owner_id))

    # db.add_all(new_events)
    existing_feed = db.execute(
        select(sql.models.ICS_URL).where(
            sql.models.ICS_URL.owner_id == owner_id,
            sql.models.ICS_URL.url == url,
        )
    ).scalar_one_or_none()
    if existing_feed is None:
        # db.add(sql.models.ICS_URL(name="Canvas Calendar", url=url, owner_id=owner_id))
        existing_feed = sql.models.ICS_URL(
            name="Canvas Calendar", url=url, owner_id=owner_id
        )
        db.add(existing_feed)
        db.flush()

    db.add_all(new_events)
    db.flush()
    db.add_all(
        sql.models.FeedCalendarEvent(
            feed_id=existing_feed.id,
            calendar_object_id=calendar_event.id,
            owner_id=owner_id,
        )
        for calendar_event in new_events
    )
    db.commit()
    return {"imported": len(new_events), "skipped": len(event_data) - len(new_events)}


@app.get('/calendar/feeds', status_code=status.HTTP_200_OK)
async def GetCanvasFeedsHandler(db: db_dependency, payload: dict = Depends(validate_token)):
    owner = FindUser(payload.get('sub'), db)
    feeds = db.execute(
        select(sql.models.ICS_URL.id).where(sql.models.ICS_URL.owner_id == owner.id)
    ).all()
    return {"count": len(feeds)}


@app.post('/calendar/feeds/reload', status_code=status.HTTP_200_OK)
def ReloadCanvasFeedsHandler(request: CalendarFeedReloadRequest, db: db_dependency, payload: dict = Depends(validate_token)):
    owner = FindUser(payload.get('sub'), db)
    feeds = db.execute(
        select(sql.models.ICS_URL).where(sql.models.ICS_URL.owner_id == owner.id)
    ).scalars().all()
    totals = {"feeds": len(feeds), "imported": 0, "skipped": 0, "failures": []}

    for feed in feeds:
        try:
            result = ImportCanvasFeed(owner.id, feed.url, request.client_timezone, db)
            totals["imported"] += result["imported"]
            totals["skipped"] += result["skipped"]
        except HTTPException as error:
            db.rollback()
            totals["failures"].append({"feed_id": feed.id, "detail": error.detail})

    return totals


@app.delete('/calendar/feeds', status_code=status.HTTP_200_OK)
async def UnsyncCanvasFeedsHandler(db: db_dependency, payload: dict = Depends(validate_token)):
    owner = FindUser(payload.get('sub'), db)
    # result = db.execute(
    #     delete(sql.models.ICS_URL).where(sql.models.ICS_URL.owner_id == owner.id)
    # )
    feed_ids = db.execute(
        select(sql.models.ICS_URL.id).where(sql.models.ICS_URL.owner_id == owner.id)
    ).scalars().all()
    imported_event_ids = db.execute(
        select(sql.models.FeedCalendarEvent.calendar_object_id).where(
            sql.models.FeedCalendarEvent.owner_id == owner.id
        )
    ).scalars().all()
    deleted_events = 0
    if imported_event_ids:
        result = db.execute(
            delete(sql.models.Calendar_Object).where(
                sql.models.Calendar_Object.owner_id == owner.id,
                sql.models.Calendar_Object.id.in_(imported_event_ids),
            )
        )
        deleted_events = result.rowcount
    db.execute(
        delete(sql.models.FeedCalendarEvent).where(
            sql.models.FeedCalendarEvent.owner_id == owner.id
        )
    )
    db.execute(delete(sql.models.ICS_URL).where(sql.models.ICS_URL.owner_id == owner.id))
    db.commit()
    # return {"unsynced": result.rowcount}
    return {"unsynced": len(feed_ids), "deleted_events": deleted_events}


@app.get('/calendar', status_code=status.HTTP_200_OK)
async def GetCalendarObjectsByUserHandler(db: db_dependency, payload: dict = Depends(validate_token)):
    owner = FindUser(payload.get('sub'), db)
    return GetCalendarObjectsByUser(owner.id, db)

@app.get('/calendar/export', status_code=status.HTTP_200_OK)
async def GetMyCalendarObjectsByMonthHandler(db: db_dependency, payload: dict = Depends(validate_token)):
    owner = FindUser(payload.get('sub'), db)
    calendarObjects = GetCalendarObjectsByMonth(owner.id, db)
    csvData = buildcsv(calendarObjects)
    return Response(content=csvData, media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="Calendar.csv"'})

@app.get('/calendar/{object_id}', status_code=status.HTTP_200_OK)
async def GetCalendarObjectByIdHandler(object_id: int, db: db_dependency, payload: dict = Depends(validate_token)):
    owner = FindUser(payload.get('sub'), db)
    calendar_object = GetCalendarObjectById(object_id, db)
    
    if calendar_object.owner_id != owner.id:
        raise HTTPException(status_code=403, detail="Access denied!")
    return calendar_object

@app.get('/api/events', status_code=status.HTTP_200_OK)
async def GetEvents():
    events = fetch_all_events()
    return {"events" : events}

@app.put('/calendar/{object_id}', status_code=status.HTTP_200_OK)
async def updateCalendarObjectByIdHandler(object_id: int, item: CalendarObjectValidation, db: db_dependency, payload: dict = Depends(validate_token)):
    owner = FindUser(payload.get('sub'), db)
    return updateCalendarObjectById(owner.id, object_id, item, db)

@app.delete('/calendar/{object_id}', status_code=status.HTTP_204_NO_CONTENT)
async def deleteCalendarObjectByIdHandler(object_id: int, db: db_dependency, payload: dict = Depends(validate_token)):
    owner = FindUser(payload.get('sub'), db)
    return deleteCalendarObjectById(owner.id, object_id, db)

@app.post("/tokenblacklist", status_code=status.HTTP_200_OK)
async def tokenBlacklistHandler(credentials: HTTPAuthorizationCredentials = Depends(security),payload: dict = Depends(validate_token)):
    token = credentials.credentials
    return blacklist.add(token, payload)

@app.post("/email-upcoming-events", status_code=status.HTTP_200_OK)
async def sendEmailHandler(db: db_dependency, payload: dict = Depends(validate_token)):
    owner = FindUser(payload.get("sub"), db)

    now = datetime.now()
    upcoming_events = (
        db.query(sql.models.Calendar_Object)
        .filter(
            sql.models.Calendar_Object.owner_id == owner.id,
            sql.models.Calendar_Object.start_time >= now
        )
        .order_by(
            sql.models.Calendar_Object.start_time.asc()
        )
        .limit(10)
        .all()
    )

    try:
        await sendEmail(owner, upcoming_events)

    except Exception:
        logging.exception("Email notification failed")

        raise HTTPException(
            status_code=500,
            detail="Unable to send email."
        )

    return {
        "message": "Email sent successfully!",
        "username": owner.username,
        "events_included": len(upcoming_events)
    }

@app.post('/resources', status_code=status.HTTP_201_CREATED)
async def AddFavoriteResourceByUserHandler(item: ResourceValidation, db: db_dependency, payload: dict = Depends(validate_token)):
    owner = FindUser(payload.get('sub'), db)
    return addFavoriteResource(owner.id, item, db)

@app.delete('/resources/{object_name}', status_code=status.HTTP_204_NO_CONTENT)
async def deleteFavoriteResourceByIdHandler(object_name: str, db: db_dependency, payload: dict = Depends(validate_token)):
    owner = FindUser(payload.get('sub'), db)
    return deleteFavoriteResourceById(owner.id, object_name, db)

@app.get('/resources', status_code=status.HTTP_200_OK)
async def GetFavoriteResourceByUserHandler(db: db_dependency, payload: dict = Depends(validate_token)):
    owner = FindUser(payload.get('sub'), db)
    return getFavoriteResources(owner.id, db)

# @app.delete('/calendar/{object_id}', status_code=status.HTTP_204_NO_CONTENT)
# async def deleteCalendarObjectByIdHandler(object_id: int, db: db_dependency, payload: dict = Depends(validate_token)):
#     owner = FindUser(payload.get('sub'), db)
#     return deleteCalendarObjectById(owner.id, object_id, db)

# @app.get('/calendar', status_code=status.HTTP_200_OK)
# async def GetCalendarObjectsByUserHandler(db: db_dependency, payload: dict = Depends(validate_token)):
#     owner = FindUser(payload.get('sub'), db)
#     return GetCalendarObjectsByUser(owner.id, db)

# @app.get('/calendar', status_code=status.HTTP_200_OK)
# async def GetCalendarObjectsByUserHandler(db: db_dependency, payload: dict = Depends(validate_token)):
#     owner = FindUser(payload.get('sub'), db)
#     return GetCalendarObjectsByUser(owner.id, db)

# @app.post('/calendar', status_code=status.HTTP_201_CREATED)
# async def CreateCalendarObjectHandler(item: CalendarObjectValidation, db: db_dependency,payload: dict = Depends(validate_token)):
#     owner = FindUser(payload.get('sub'), db)
#     return CreateCalendarObject(owner.id, item, db)


# Add-on: email the signed-in user events dated today through next week.
from signin_email_hook import install_signin_email
install_signin_email(app)
