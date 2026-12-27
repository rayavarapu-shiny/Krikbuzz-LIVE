from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.ball import Ball
from app.models.match import Match

router = APIRouter(prefix="/api/matches", tags=["Balls"])


@router.get("/{match_id}/balls")
def get_balls(
    match_id: str,
    since: int = Query(default=0, ge=0),
    db: Session = Depends(get_db)
):
    match = (
        db.query(Match)
        .filter(Match.id == match_id)
        .first()
    )

    if not match:
        raise HTTPException(
            status_code=404,
            detail="Match not found."
        )

    balls = (
        db.query(Ball)
        .filter(
            Ball.match_id == match_id,
            Ball.seq > since
        )
        .order_by(Ball.seq.asc())
        .all()
    )

    return {
        "balls": [
            {
                "seq": ball.seq,
                "innings": ball.innings,
                "over": ball.over_number,
                "ball": ball.ball_number,
                "runs": ball.runs,
                "extras": ball.extras,
                "total_runs": ball.total_runs,
                "is_wicket": ball.is_wicket,
                "is_legal": ball.is_legal,
                "commentary": ball.commentary
            }
            for ball in balls
        ]
    }