from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base
import urllib.parse

from typing import Annotated
from sqlalchemy.orm import Session
from fastapi import Depends, HTTPException

# from sql.models import Accounts
import sql.models
from sql.validation import AccountValidation

# These variables are hardcoded for my PC's settiongs for SQL Workbench CE.
# For now, you can modify these to the settings you may have for you,
# however the finished product should be a default global setting + script that auto connects to the database 
from sql.security import hash_password, verify_password 

username = 'root'
password = urllib.parse.quote_plus('alpine55@')
host = 'localhost'
port = '3306'
db_name = 'nineratlas'
DATABASE_URL = f'mysql+pymysql://{username}:{password}@{host}:{port}/{db_name}'

engine = create_engine(DATABASE_URL)

Local_session = sessionmaker(bind=engine, autoflush=False)

Base = declarative_base()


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
    return {
        'message' : 'Login Successful'
    }