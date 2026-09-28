from fastapi import FastAPI, Depends, HTTPException, status
from typing import Annotated
from sqlalchemy.orm import Session
from sqlalchemy import select

# imports from py files
import sql.models
from sql.database import engine, get_db, Base, db_dependency
from sql.validation import AccountValidation, LoginRequest
from sql.database import FindUser, CreateAccount, LoginCredentials


app = FastAPI()
sql.models.Base.metadata.create_all(bind=engine)

@app.post('/create_account', status_code=status.HTTP_201_CREATED)
async def CreateAccountHandler(user: AccountValidation, db: db_dependency):
    return CreateAccount(user, db)
    # new_user = sql.models.Accounts(**user.model_dump())
    # db.add(new_user)
    # db.commit()
    # db.refresh(new_user)
    # return {
    #     'message' : 'User was created successfully'
    # }

@app.get('/users/{username}', status_code=status.HTTP_200_OK)
async def FindUserHandler(username: str, db: db_dependency):
    return FindUser(username, db)
    # query = select(sql.models.Accounts).where(sql.models.Accounts.username == username)
    # result = db.execute(query)
    # user = result.scalar_one_or_none()
    # if user is None:
    #     raise HTTPException(status_code=404, detail="User not found")
    # return {user.username, user.email}
    
@app.post('/login', status_code=status.HTTP_200_OK)
async def LoginCredentialsHandler(credentials: LoginRequest, db: db_dependency):
    return LoginCredentials(credentials.username, credentials.password, db)