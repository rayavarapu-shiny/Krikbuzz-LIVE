from sqlalchemy import Column, String, DateTime
from sqlalchemy.sql import func
from app.database import Base
from app.models.match import Match
from app.models.ball import Ball

class Match(Base):
    __tablename__ = "matches"

    id = Column(String(50), primary_key=True)
    team1 = Column(String(100), nullable=False)
    team2 = Column(String(100), nullable=False)
    status = Column(String(20), default="live")
    created_at = Column(DateTime, server_default=func.now())