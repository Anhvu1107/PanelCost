import os
from datetime import date, datetime
from typing import Annotated
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from fastapi import Depends
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

load_dotenv()
ZONE = ZoneInfo("Asia/Ho_Chi_Minh")
DEMO = os.getenv("APP_ENV") in ("development", "test")
engine = create_engine(
    os.environ["DATABASE_URL"], pool_pre_ping=True, hide_parameters=True
)


def today():
    day = os.getenv("DEMO_DATE") if DEMO else None
    return date.fromisoformat(day) if day else datetime.now(ZONE).date()


def session():
    with Session(engine) as db, db.begin():
        yield db


DB = Annotated[Session, Depends(session, scope="function")]
