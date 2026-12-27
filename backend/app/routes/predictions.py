from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel, Field

from app.database import get_db
from app.models.prediction import Prediction
from app.models.user import User
from app.models.match import Match
from app.models.ball import Ball
from app.routes.auth import get_current_user

router = APIRouter(prefix="/api/matches", tags=["Predictions"])


class PredictionRequest(BaseModel):
    innings: int = Field(ge=1, le=2)
    over: int = Field(ge=0, le=19)
    bucket: str


@router.post("/{match_id}/predictions")
def create_prediction(
    match_id: str,
    request: PredictionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if request.bucket not in ["0-5", "6-10", "11+"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid prediction bucket."
        )

    match = db.query(Match).filter(Match.id == match_id).first()

    if not match:
        raise HTTPException(status_code=404, detail="Match not found.")

    if match.status != "live":
        raise HTTPException(status_code=400, detail="Match is not live.")

    existing = db.query(Prediction).filter(
        Prediction.user_id == current_user.id,
        Prediction.match_id == match_id,
        Prediction.innings == request.innings,
        Prediction.over_number == request.over
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="You have already predicted for this over."
        )

    over_started = db.query(Ball).filter(
        Ball.match_id == match_id,
        Ball.innings == request.innings,
        Ball.over_number == request.over
    ).count()

    if over_started > 0:
        raise HTTPException(
            status_code=400,
            detail="This over has already started."
        )

    prediction = Prediction(
        user_id=current_user.id,
        match_id=match_id,
        innings=request.innings,
        over_number=request.over,
        bucket=request.bucket,
        points=0
    )

    db.add(prediction)
    db.commit()
    db.refresh(prediction)

    return {
        "message": "Prediction submitted successfully.",
        "prediction": {
            "id": prediction.id,
            "innings": prediction.innings,
            "over": prediction.over_number,
            "bucket": prediction.bucket,
            "points": prediction.points
        }
    }


@router.get("/{match_id}/leaderboard")
def get_leaderboard(
    match_id: str,
    db: Session = Depends(get_db)
):
    match = db.query(Match).filter(Match.id == match_id).first()

    if not match:
        raise HTTPException(status_code=404, detail="Match not found.")

    results = (
        db.query(
            User.id,
            User.name,
            func.coalesce(func.sum(Prediction.points), 0).label("points"),
            func.count(Prediction.id).label("predictions")
        )
        .join(Prediction, Prediction.user_id == User.id)
        .filter(Prediction.match_id == match_id)
        .group_by(User.id, User.name)
        .order_by(func.sum(Prediction.points).desc(), User.name.asc())
        .all()
    )

    return {
        "leaderboard": [
            {
                "rank": index + 1,
                "user_id": row.id,
                "name": row.name,
                "points": int(row.points),
                "predictions": int(row.predictions)
            }
            for index, row in enumerate(results)
        ]
    }