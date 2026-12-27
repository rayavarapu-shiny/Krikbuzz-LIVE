import os

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import func

from google import genai

from app.database import get_db
from app.models.ball import Ball
from app.models.match import Match
from app.routes.auth import get_current_user

router = APIRouter(prefix="/api/matches", tags=["AI Match Assistant"])


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)


@router.post("/{match_id}/ask")
def ask_match(
    match_id: str,
    request: AskRequest,
    _current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    del _current_user

    latest_innings = (
        db.query(func.max(Ball.innings))
        .filter(Ball.match_id == match_id)
        .scalar()
    ) or 1

    innings_balls = (
        db.query(Ball)
        .filter(
            Ball.match_id == match_id,
            Ball.innings == latest_innings
        )
        .order_by(Ball.seq.desc())
        .all()
    )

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

    total_runs = sum(ball.total_runs for ball in innings_balls)
    wickets = sum(1 for ball in innings_balls if ball.is_wicket)
    legal_balls = sum(1 for ball in innings_balls if ball.is_legal)

    target = None
    runs_needed = None

    if latest_innings == 2:
        first_innings_runs = (
            db.query(func.sum(Ball.total_runs))
            .filter(
                Ball.match_id == match_id,
                Ball.innings == 1
            )
            .scalar()
        ) or 0

        target = first_innings_runs + 1
        runs_needed = max(target - total_runs, 0)

    recent_balls = innings_balls[:12]

    recent_commentary = "\n".join(
        f"Over {ball.over_number + 1}.{ball.ball_number}: "
        f"{ball.commentary} ({ball.total_runs} runs)"
        for ball in recent_balls
    )

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="AI service is not configured."
        )

    prompt = f"""
You are Krikbuzz LIVE, an AI cricket match assistant.

Match: {match.team1} vs {match.team2}
Current innings: {latest_innings}
Current batting team: {match.team1 if latest_innings == 1 else match.team2}
Current score: {total_runs}/{wickets}
Overs: {legal_balls // 6}.{legal_balls % 6}
Match status: {match.status}
Target: {target if target is not None else "Not applicable"}
Runs needed to win: {
        runs_needed if runs_needed is not None else "Not applicable"
    }

Recent ball commentary:
{recent_commentary}

User question:
{request.question}

Instructions:
- Answer in simple English.
- Keep the answer short and clear.
- Use only the match information provided.
- Do not invent player names or statistics.
- If information is unavailable, say so.
"""

    try:
        client = genai.Client(api_key=api_key)

        response = client.models.generate_content(
            model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
            contents=prompt
        )

        answer = response.text

        if not answer:
            raise HTTPException(
                status_code=502,
                detail="AI could not generate an answer."
            )

        return {
            "answer": answer.strip()
        }

    except HTTPException:
        raise

    except Exception as e:
        print("GEMINI ERROR:", repr(e))
        raise HTTPException(
            status_code=502,
            detail="AI service is temporarily unavailable."
        )