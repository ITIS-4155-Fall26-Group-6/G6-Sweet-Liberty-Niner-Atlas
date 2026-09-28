from pydantic import BaseModel

# Validates the recieved data matches the format in models.py
class AccountValidation(BaseModel):
    username : str
    email : str
    password : str
    
class LoginRequest(BaseModel):
    username: str
    password: str