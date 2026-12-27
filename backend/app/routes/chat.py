from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.ai.moderation import is_abusive_message
from app.database import get_db
from app.models.chat import Chat
from app.models.match import Match
from app.models.user import User
from app.routes.auth import get_current_user

router = APIRouter(prefix="/api/matches", tags=["Fan Chat"])


class ChatRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500)


@router.get("/{match_id}/chat")
def get_chat(
    match_id: str,
    db: Session = Depends(get_db)
):
    match = (
        db.query(Match)
        .filter(Match.id == match_id)
        .first()
    )

    if not match:
        raise HTTPException(status_code=404, detail="Match not found.")

    messages = (
        db.query(Chat, User.name)
        .join(User, Chat.user_id == User.id)
        .filter(
            Chat.match_id == match_id,
            Chat.is_blocked == False
        )
        .order_by(desc(Chat.created_at))
        .limit(50)
        .all()
    )

    messages.reverse()

    return {
        "messages": [
            {
                "id": chat.id,
                "user_id": chat.user_id,
                "name": name,
                "text": chat.message,
                "created_at": chat.created_at.isoformat()
                if chat.created_at else None
            }
            for chat, name in messages
        ]
    }


@router.post("/{match_id}/chat")
def send_chat(
    match_id: str,
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    message_text = request.text.strip()

    if not message_text:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty."
        )

    match = (
        db.query(Match)
        .filter(Match.id == match_id)
        .first()
    )

    if not match:
        raise HTTPException(status_code=404, detail="Match not found.")

    recent_messages = (
        db.query(Chat)
        .filter(
            Chat.user_id == current_user.id,
            Chat.match_id == match_id,
            Chat.created_at >= datetime.now(timezone.utc) - timedelta(seconds=10)
        )
        .count()
    )

    if recent_messages >= 5:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded. Please wait before chatting again."
        )

    if is_abusive_message(message_text):
        raise HTTPException(
            status_code=422,
            detail="Message was blocked by moderation."
        )

    new_message = Chat(
        user_id=current_user.id,
        match_id=match_id,
        message=message_text,
        is_blocked=False
    )

    db.add(new_message)
    db.commit()
    db.refresh(new_message)

    return {
        "message": "Message sent successfully.",
        "chat": {
            "id": new_message.id,
            "user_id": current_user.id,
            "name": current_user.name,
            "text": new_message.message,
            "created_at": new_message.created_at.isoformat()
            if new_message.created_at else None
        }
    }