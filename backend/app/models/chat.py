from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    ForeignKey,
    DateTime,
    text
)

from app.database import Base


class Chat(Base):
    __tablename__ = "chat"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    match_id = Column(
        String(50),
        ForeignKey("matches.id"),
        nullable=False
    )

    message = Column(
        String(500),
        nullable=False
    )

    is_blocked = Column(
        Boolean,
        default=False,
        nullable=False
    )

    created_at = Column(
        DateTime,
        server_default=text("CURRENT_TIMESTAMP"),
        nullable=False
    )