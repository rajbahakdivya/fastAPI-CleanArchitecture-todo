# Standard libary imports
import os
from typing import Annotated

#Third-party
from fastapi import Depends
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session, declarative_base

load_dotenv()

"""Added DATABASE_URL enviroment variable to .env file  """
DATABASE_URL = os.getenv("DATABASE_URL")

"""Or hard code like this:
DATABASE_URL="postgresql://postgres:12345@localhost:5432/cleanarchitecture"
"""

engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


DbSession = Annotated[Session, Depends(get_db)]
