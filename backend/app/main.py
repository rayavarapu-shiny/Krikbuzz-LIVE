import asyncio
from contextlib import asynccontextmanager

from fastapi import (
    Depends,
    FastAPI,
    HTTPException,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func

from app.database import Base, engine, SessionLocal
from app.routes.auth import router as auth_router
from app.routes.balls import router as balls_router
from app.routes.predictions import router as predictions_router
from app.routes.chat import router as chat_router
from app.routes.ask import router as ask_router
from app.routes.auth import require_admin

from app.models.user import User
from app.models.match import Match
from app.models.ball import Ball
from app.models.chat import Chat

from app.simulator import simulate_balls


simulator_task = None


@asynccontextmanager
async def lifespan(_app):
    await start_simulator()

    try:
        yield
    finally:
        await stop_simulator()


app = FastAPI(
    title="Krikbuzz LIVE",
    description="Live Cricket Match Centre with AI",
    version="1.0.0",
    lifespan=lifespan
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


app.include_router(auth_router)
app.include_router(balls_router)
app.include_router(predictions_router)
app.include_router(chat_router)
app.include_router(ask_router)


Base.metadata.create_all(bind=engine)


async def start_simulator():
    global simulator_task

    db = SessionLocal()

    try:
        match = (
            db.query(Match)
            .filter(Match.id == "demo")
            .first()
        )

        if not match:
            match = Match(
                id="demo",
                team1="India",
                team2="Australia",
                status="live"
            )

            db.add(match)
            db.commit()

    finally:
        db.close()

    if simulator_task is None or simulator_task.done():
        simulator_task = asyncio.create_task(simulate_balls())

    print("Krikbuzz LIVE started successfully!")


async def stop_simulator():
    global simulator_task

    if simulator_task:
        simulator_task.cancel()

        try:
            await simulator_task
        except asyncio.CancelledError:
            pass

    print("Krikbuzz LIVE stopped.")


@app.get("/")
def home():
    return {
        "message": "Welcome to Krikbuzz LIVE!",
        "status": "Running"
    }


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/matches")
def get_matches():
    db = SessionLocal()

    try:
        matches = db.query(Match).all()

        return {
            "matches": [
                {
                    "id": match.id,
                    "team1": match.team1,
                    "team2": match.team2,
                    "status": match.status
                }
                for match in matches
            ]
        }

    finally:
        db.close()


@app.post("/api/matches/{match_id}/simulate")
def simulate_match(
    match_id: str,
    _admin=Depends(require_admin)
):
    del _admin

    db = SessionLocal()

    try:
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

        return {
            "message": "Demo simulation is already running.",
            "match_id": match_id
        }

    finally:
        db.close()


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()

    match_id = websocket.query_params.get("matchId", "demo")

    try:
        last_seq = max(
            0,
            int(websocket.query_params.get("since", "0"))
        )
    except ValueError:
        last_seq = 0

    last_status = None
    last_chat_id = 0
    commentary_by_seq = {}

    print(
        f"WebSocket connected: match={match_id}, since={last_seq}"
    )

    try:
        while True:
            db = SessionLocal()

            try:
                match = (
                    db.query(Match)
                    .filter(Match.id == match_id)
                    .first()
                )

                if not match:
                    await websocket.send_json({
                        "type": "error",
                        "message": "Match not found"
                    })

                    await asyncio.sleep(1)
                    continue

                current_status = match.status

                current_max_seq = (
                    db.query(func.max(Ball.seq))
                    .filter(Ball.match_id == match_id)
                    .scalar()
                    or 0
                )

                # Detect completed match transitioning to a new match.
                match_reset = (
                    last_status == "completed"
                    and current_status == "live"
                )

                # Also detect deleted ball history.
                if last_seq > 0 and current_max_seq < last_seq:
                    match_reset = True

                if match_reset:
                    last_seq = 0
                    commentary_by_seq.clear()

                    await websocket.send_json({
                        "type": "match_reset",
                        "matchId": match_id,
                        "status": current_status
                    })

                last_status = current_status

                # Read only balls after the current sequence.
                balls = (
                    db.query(Ball)
                    .filter(
                        Ball.match_id == match_id,
                        Ball.seq > last_seq
                    )
                    .order_by(Ball.seq.asc())
                    .all()
                )

                for ball in balls:
                    await websocket.send_json({
                        "type": "ball",
                        "matchId": match_id,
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
                    })

                    last_seq = ball.seq
                    commentary_by_seq[ball.seq] = ball.commentary

                # Check commentary updates for recently delivered balls.
                recent_balls = (
                    db.query(Ball)
                    .filter(
                        Ball.match_id == match_id,
                        Ball.seq <= last_seq,
                        Ball.seq > max(0, last_seq - 20)
                    )
                    .order_by(Ball.seq.asc())
                    .all()
                )

                for ball in recent_balls:
                    previous = commentary_by_seq.get(ball.seq)

                    if (
                        previous is not None
                        and previous != ball.commentary
                    ):
                        await websocket.send_json({
                            "type": "commentary",
                            "matchId": match_id,
                            "seq": ball.seq,
                            "commentary": ball.commentary
                        })

                    commentary_by_seq[ball.seq] = ball.commentary

                chats = (
                    db.query(Chat, User.name)
                    .join(User, Chat.user_id == User.id)
                    .filter(
                        Chat.match_id == match_id,
                        Chat.id > last_chat_id,
                        Chat.is_blocked == False
                    )
                    .order_by(Chat.id.asc())
                    .all()
                )

                for chat, name in chats:
                    await websocket.send_json({
                        "type": "chat",
                        "matchId": match_id,
                        "id": chat.id,
                        "user_id": chat.user_id,
                        "name": name,
                        "text": chat.message,
                        "created_at": (
                            chat.created_at.isoformat()
                            if chat.created_at else None
                        )
                    })

                    last_chat_id = chat.id

            finally:
                db.close()

            await asyncio.sleep(1)

    except WebSocketDisconnect:
        print("WebSocket client disconnected")

    except Exception as error:
        print("WebSocket error:", error)

        try:
            await websocket.close()
        except Exception:
            pass