# How To Test Backend (as of 9/17)

### Reminder: 
I have yet to add a command for the "pycache" folders, so in the meantime, make sure to delete them and do not commit them; otherwise, changes you make can be disregarded and will not be noticed by FastAPI during testing.

### Required to Install
* SQL WorkBench Application & Server [(latest ver)](https://dev.mysql.com/downloads/installer/)
### Command Line (pip) Installs
* FastAPI
* SQLAlchemy
* Pydantic
* mysql-connector-python

### Note:
_Upon installing SQL Workbench, set up a localhost server. This is what the backend will connect to_

### Additionally:
```
username = 'root'
password = urllib.parse.quote_plus('alpine55@')
host = 'localhost'
port = '3306'
db_name = 'nineratlas'
DATABASE_URL = f'mysql+pymysql://{username}:{password}@{host}:{port}/{db_name}'
```
**You will need to change these variables (in database.py) to the settings you set for YOUR SQL Server; otherwise the backend will not connect**

# VSCode Steps

After you've installed everything, simply launch a terminal in VSCode and run ```uvicorn main:app --reload```; everything should start up.

> MAKE SURE YOU HAVE THE SQL SERVER AND FASTAPI SERVER RUNNING BEFORE TESTING THE FUNCTIONS!!

### The Backend currently can:
* Create an Account
* Find an account by username
* Login + Credential Check

To test the functions, I suggest watching [this video](https://www.youtube.com/watch?v=zzOwU41UjTM&t=878s) and skipping to the part where he's accessing the FastAPI server.
