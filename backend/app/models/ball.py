from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, UniqueConstraint
from app.database import Base


class Ball(Base):
    __tablename__ = "balls"

    __table_args__ = (
        UniqueConstraint("match_id", "seq", name="uq_match_ball_seq"),
    )

    id = Column(Integer, primary_key=True, index=True)

    match_id = Column(
        String(50),
        ForeignKey("matches.id"),
        nullable=False
    )

    seq = Column(Integer, nullable=False)
    innings = Column(Integer, default=1, nullable=False)
    over_number = Column(Integer, nullable=False)
    ball_number = Column(Integer, nullable=False)

    runs = Column(Integer, default=0)
    extras = Column(Integer, default=0)
    total_runs = Column(Integer, default=0)

    is_wicket = Column(Boolean, default=False)
    is_legal = Column(Boolean, default=True)

    commentary = Column(String(255))