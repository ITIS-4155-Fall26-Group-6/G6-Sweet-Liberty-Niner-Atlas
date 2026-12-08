from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional

# Validates the recieved data matches the format in models.py
class AccountValidation(BaseModel):
    username : str
    email : str
    password : str
    
class LoginRequest(BaseModel):
    username: str
    password: str

class CalendarObjectValidation(BaseModel):
    name: str
    start_time: datetime
    end_time: Optional[datetime] = None
    place: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    info: str
    type: str

class CalendarImportRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2048)
    client_timezone: str

class CalendarFeedReloadRequest(BaseModel):
    client_timezone: str

class ResourceValidation(BaseModel):
    name: str