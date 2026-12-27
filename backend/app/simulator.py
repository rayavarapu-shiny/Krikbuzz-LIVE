import asyncio
import random

from sqlalchemy import func

from app.ai.commentary import generate_ball_commentary
from app.database import SessionLocal
from app.models.ball import Ball
from app.models.match import Match
from app.models.prediction import Prediction


MATCH_ID = "demo"
MAX_OVERS = 20
BALL_INTERVAL = 3
MATCH_RESET_DELAY = 15

_next_seq = 1
_commentary_tasks = set()


def reset_demo_data(db):
    db.query(Prediction).filter(
        Prediction.match_id == MATCH_ID
    ).delete(synchronize_session=False)

    db.query(Ball).filter(
        Ball.match_id == MATCH_ID
    ).delete(synchronize_session=False)

    db.commit()


def initialize_sequence(db):
    global _next_seq

    max_seq = (
        db.query(func.max(Ball.seq))
        .filter(Ball.match_id == MATCH_ID)
        .scalar()
    )

    _next_seq = (max_seq or 0) + 1


def get_bucket(total_runs):
    if total_runs <= 5:
        return "0-5"
    if total_runs <= 10:
        return "6-10"
    return "11+"


def get_bucket_index(bucket):
    return ["0-5", "6-10", "11+"].index(bucket)


def score_over_predictions(db, innings, over_number, allow_partial=False):
    over_balls = (
        db.query(Ball)
        .filter(
            Ball.match_id == MATCH_ID,
            Ball.innings == innings,
            Ball.over_number == over_number
        )
        .all()
    )

    legal_balls = sum(1 for ball in over_balls if ball.is_legal)

    if legal_balls < 6 and not allow_partial:
        return

    actual_runs = sum(ball.total_runs for ball in over_balls)
    actual_index = get_bucket_index(get_bucket(actual_runs))

    predictions = (
        db.query(Prediction)
        .filter(
            Prediction.match_id == MATCH_ID,
            Prediction.innings == innings,
            Prediction.over_number == over_number
        )
        .all()
    )

    for prediction in predictions:
        distance = abs(
            get_bucket_index(prediction.bucket) - actual_index
        )

        prediction.points = (
            10 if distance == 0
            else 3 if distance == 1
            else 0
        )

    db.commit()


def generate_ball(db, innings, over_number, ball_number):
    global _next_seq

    is_extra = random.random() < 0.04

    if is_extra:
        runs = 0
        extras = 1
        total_runs = 1
        is_legal = False
    else:
        runs = random.choices(
            [0, 1, 2, 3, 4, 6],
            weights=[30, 35, 10, 2, 15, 8]
        )[0]

        extras = 0
        total_runs = runs
        is_legal = True

    is_wicket = (
        not is_extra
        and random.random() < 0.04
    )

    if is_wicket:
        commentary = "OUT! The batter is dismissed!"
    elif is_extra:
        commentary = "Extra run! The delivery is wide."
    elif runs == 6:
        commentary = "SIX! What a massive hit!"
    elif runs == 4:
        commentary = "FOUR! Beautiful boundary!"
    elif runs == 0:
        commentary = "Dot ball! No runs scored."
    else:
        commentary = f"{runs} run(s) taken."

    ball = Ball(
        match_id=MATCH_ID,
        seq=_next_seq,
        innings=innings,
        over_number=over_number,
        ball_number=ball_number,
        runs=runs,
        extras=extras,
        total_runs=total_runs,
        is_wicket=is_wicket,
        is_legal=is_legal,
        commentary=commentary
    )

    db.add(ball)
    db.commit()
    db.refresh(ball)

    _next_seq += 1

    return ball


def update_match_status(db, status):
    match = (
        db.query(Match)
        .filter(Match.id == MATCH_ID)
        .first()
    )

    if match:
        match.status = status
        db.commit()


async def update_ai_commentary(ball_id, ball_data):
    try:
        commentary = await asyncio.to_thread(
            generate_ball_commentary,
            ball_data
        )

        if not commentary:
            return

        db = SessionLocal()

        try:
            ball = (
                db.query(Ball)
                .filter(
                    Ball.id == ball_id,
                    Ball.match_id == MATCH_ID
                )
                .first()
            )

            if ball:
                ball.commentary = commentary
                db.commit()

        finally:
            db.close()

    except asyncio.CancelledError:
        raise

    except Exception as error:
        print("COMMENTARY ERROR:", repr(error))


def schedule_ai_commentary(ball):
    task = asyncio.create_task(
        update_ai_commentary(
            ball.id,
            {
                "innings": ball.innings,
                "over": ball.over_number + 1,
                "ball": ball.ball_number,
                "runs": ball.runs,
                "extras": ball.extras,
                "total_runs": ball.total_runs,
                "is_wicket": ball.is_wicket,
                "is_legal": ball.is_legal
            }
        )
    )

    _commentary_tasks.add(task)
    task.add_done_callback(_commentary_tasks.discard)


async def finish_commentary_tasks():
    if _commentary_tasks:
        await asyncio.gather(
            *list(_commentary_tasks),
            return_exceptions=True
        )

        _commentary_tasks.clear()


async def simulate_innings(db, innings, target=None):
    legal_balls = 0
    wickets = 0

    while (
        legal_balls < MAX_OVERS * 6
        and wickets < 10
    ):
        current_score = (
            db.query(func.sum(Ball.total_runs))
            .filter(
                Ball.match_id == MATCH_ID,
                Ball.innings == innings
            )
            .scalar()
            or 0
        )

        if target is not None and current_score >= target:
            break

        over_number = legal_balls // 6
        ball_number = (legal_balls % 6) + 1

        ball = generate_ball(
            db,
            innings,
            over_number,
            ball_number
        )

        schedule_ai_commentary(ball)

        if ball.is_legal:
            legal_balls += 1

        if ball.is_wicket:
            wickets += 1

        if ball.is_legal and legal_balls % 6 == 0:
            score_over_predictions(
                db,
                innings,
                over_number
            )

        if target is not None:
            current_score = (
                db.query(func.sum(Ball.total_runs))
                .filter(
                    Ball.match_id == MATCH_ID,
                    Ball.innings == innings
                )
                .scalar()
                or 0
            )

            if current_score >= target:
                break

        await asyncio.sleep(BALL_INTERVAL)

    if legal_balls % 6 != 0:
        score_over_predictions(
            db,
            innings,
            legal_balls // 6,
            allow_partial=True
        )

    total_runs = (
        db.query(func.sum(Ball.total_runs))
        .filter(
            Ball.match_id == MATCH_ID,
            Ball.innings == innings
        )
        .scalar()
        or 0
    )

    print(
        f"Innings {innings} finished: "
        f"{total_runs} runs, "
        f"{wickets} wickets, "
        f"{legal_balls // 6}.{legal_balls % 6} overs"
    )

    return total_runs


async def simulate_balls():
    global _next_seq

    db = SessionLocal()

    try:
        match = (
            db.query(Match)
            .filter(Match.id == MATCH_ID)
            .first()
        )

        if not match:
            match = Match(
                id=MATCH_ID,
                team1="India",
                team2="Australia",
                status="live"
            )

            db.add(match)
            db.commit()

        reset_demo_data(db)
        initialize_sequence(db)
        update_match_status(db, "live")

    finally:
        db.close()

    while True:
        db = SessionLocal()

        try:
            print("Starting new demo match...")

            update_match_status(db, "live")

            first_innings_runs = await simulate_innings(
                db,
                innings=1
            )

            target = first_innings_runs + 1

            second_innings_runs = await simulate_innings(
                db,
                innings=2,
                target=target
            )

            await finish_commentary_tasks()

            update_match_status(db, "completed")

            print("Match completed.")

            await asyncio.sleep(MATCH_RESET_DELAY)

            reset_demo_data(db)

            # Reset sequence for the next demo match.
            _next_seq = 1

            update_match_status(db, "live")

            print("Starting next demo match...")

        except asyncio.CancelledError:
            raise

        except Exception as error:
            db.rollback()
            initialize_sequence(db)

            print("SIMULATOR ERROR:", repr(error))
            await asyncio.sleep(5)

        finally:
            db.close()