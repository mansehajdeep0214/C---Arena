from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.models import Question, TestSession, User
from app.schemas.leaderboard import LeaderboardEntry


router = APIRouter(prefix="/leaderboard", tags=["Leaderboard"])


@router.get("", response_model=List[LeaderboardEntry])
def get_leaderboard(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """
    Transparent ranking rules:
    - Each completed or timed-out test session is counted at most once (no duplicate submission counting).
    - Ranked by total_marks_earned DESC, average_score DESC, tests_attempted ASC, username ASC.
    """
    users = db.query(User).filter(User.is_active == True).all()
    rows = []

    for u in users:
        completed_tests = (
            db.query(TestSession)
            .filter(
                TestSession.user_id == u.id,
                TestSession.status.in_(["completed", "timed_out"]),
            )
            .all()
        )
        tests_attempted = len(completed_tests)
        total_marks = sum(t.total_score for t in completed_tests)
        avg_score = round(total_marks / tests_attempted, 2) if tests_attempted > 0 else 0.0
        contributed = (
            db.query(Question)
            .filter(Question.author_id == u.id, Question.status == "published")
            .count()
        )
        rows.append(
            {
                "user_id": u.id,
                "username": u.username,
                "full_name": u.full_name,
                "total_marks_earned": total_marks,
                "tests_attempted": tests_attempted,
                "average_score": avg_score,
                "questions_contributed": contributed,
            }
        )

    rows.sort(
        key=lambda r: (
            -r["total_marks_earned"],
            -r["average_score"],
            r["tests_attempted"],
            r["username"].lower(),
        )
    )

    return [
        LeaderboardEntry(rank=idx, **row)
        for idx, row in enumerate(rows, start=1)
    ]
