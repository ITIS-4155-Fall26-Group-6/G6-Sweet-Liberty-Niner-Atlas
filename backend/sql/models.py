from sql.database import Base
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey
from sqlalchemy.orm import relationship
        
class Accounts(Base):
        __tablename__ = "users"
        id = Column(Integer, primary_key=True, index=True)
        username = Column(String(50), index=True, unique=True)
        email = Column(String(50), index=True, unique=True)
        password = Column(String(255), nullable=False, index=True)

# TODO: Class Calendar: Child class to accounts. Each calendar has a name(STR), and info(STR)
# TODO: Class Course: Child Class to Calendar. Each Course has a name(STR), a course code(INT(4)), metting times, and info(STR)
# TODO: Class Event: Child Class to Calendar. Each Event has a name(STR), a time, a location, and description, and info(STR)
# TODO: Class Asignment: Child Class to Course. Each Asignment has a name(STR), a due date, and info(STR)