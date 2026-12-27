from sqlalchemy import Column, String, DateTime, text
from app.database import Base


class Match(Base):
    __tablename__ = "matches"

    id = Column(
        String(50),
        primary_key=True,
        index=True
    )

    team1 = Column(
        String(100),
        nullable=False
    )

    team2 = Column(
        String(100),
        nullable=False
    )

    status = Column(
        String(20),
        default="live",
        nullable=False
    )

    created_at = Column(
        DateTime,
        server_default=text("CURRENT_TIMESTAMP"),
        nullable=False
    )