from datetime import datetime, timedelta, timezone
import random
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user
from app.core.config import settings
from app.database.session import get_db
from app.models.models import (
    Question,
    Submission,
    TestSession,
    TestSessionQuestion,
    User,
)
from app.schemas.test_session import (
    QuestionResultBreakdown,
    TestHistoryItem,
    TestQuestionState,
    TestResultSummary,
    TestSessionResponse,
)
from app.services.question_service import (
    build_public_question_detail,
    get_version_for_question,
)


router = APIRouter(prefix="/tests", tags=["Tests"])


def _ensure_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _finalize_test_session(db: Session, session: TestSession, force_timed_out: bool = False) -> TestSession:
    if session.status != "in_progress":
        return session

    now = datetime.now(timezone.utc)
    started = _ensure_utc(session.started_at)
    expires = _ensure_utc(session.expires_at)

    is_expired = now >= expires or force_timed_out
    session.status = "timed_out" if is_expired else "completed"
    session.submitted_at = expires if is_expired and now > expires else now

    elapsed = int((_ensure_utc(session.submitted_at) - started).total_seconds())
    max_allowed = session.duration_minutes * 60
    session.time_taken_seconds = max(0, min(elapsed, max_allowed))

    total_score = sum(q.best_score for q in session.session_questions)
    session.total_score = total_score
    session.max_score = len(session.session_questions) * 5
    session.percentage = round((total_score / session.max_score) * 100, 2) if session.max_score > 0 else 0.0

    db.commit()
    db.refresh(session)
    return session


def _sync_expiry_if_needed(db: Session, session: TestSession) -> TestSession:
    if session.status == "in_progress":
        now = datetime.now(timezone.utc)
        if now >= _ensure_utc(session.expires_at):
            return _finalize_test_session(db, session, force_timed_out=True)
    return session


def _build_test_session_response(db: Session, session: TestSession) -> TestSessionResponse:
    now = datetime.now(timezone.utc)
    expires = _ensure_utc(session.expires_at)
    remaining = max(0, int((expires - now).total_seconds())) if session.status == "in_progress" else 0

    q_states: List[TestQuestionState] = []
    for tsq in sorted(session.session_questions, key=lambda x: x.order_index):
        qv = tsq.question_version
        latest_code = tsq.latest_submission.source_code if tsq.latest_submission else None
        q_states.append(
            TestQuestionState(
                order_index=tsq.order_index,
                question_id=tsq.question_id,
                question_version_id=tsq.question_version_id,
                best_score=tsq.best_score,
                answered=tsq.latest_submission_id is not None,
                latest_submission_id=tsq.latest_submission_id,
                latest_source_code=latest_code,
                question=build_public_question_detail(tsq.question, qv),
            )
        )

    return TestSessionResponse(
        id=session.id,
        status=session.status,
        duration_minutes=session.duration_minutes,
        started_at=session.started_at,
        expires_at=session.expires_at,
        submitted_at=session.submitted_at,
        total_score=session.total_score,
        max_score=session.max_score,
        percentage=session.percentage,
        time_taken_seconds=session.time_taken_seconds,
        remaining_seconds=remaining,
        questions=q_states,
    )


def _build_test_result_summary(session: TestSession) -> TestResultSummary:
    breakdowns: List[QuestionResultBreakdown] = []
    total_passed = 0
    total_failed = 0

    for tsq in sorted(session.session_questions, key=lambda x: x.order_index):
        sub = tsq.latest_submission
        qv = tsq.question_version
        if sub is not None:
            passed_cnt = sub.passed_scored_count
            failed_cnt = sub.failed_scored_count
            tc6 = sub.tc6_passed
            sub_status = sub.status
            code = sub.source_code
            score = tsq.best_score
        else:
            passed_cnt = 0
            failed_cnt = 5
            tc6 = None
            sub_status = "Unattempted"
            code = None
            score = 0

        total_passed += passed_cnt
        total_failed += failed_cnt
        breakdowns.append(
            QuestionResultBreakdown(
                order_index=tsq.order_index,
                question_id=tsq.question_id,
                title=qv.title,
                difficulty=qv.difficulty,
                topic=qv.topic,
                score=score,
                max_score=5,
                passed_scored_count=passed_cnt,
                failed_scored_count=failed_cnt,
                tc6_passed=tc6,
                status=sub_status,
                latest_submission_id=tsq.latest_submission_id,
                source_code=code,
            )
        )

    return TestResultSummary(
        id=session.id,
        status=session.status,
        started_at=session.started_at,
        submitted_at=session.submitted_at,
        duration_minutes=session.duration_minutes,
        time_taken_seconds=session.time_taken_seconds,
        total_score=session.total_score,
        max_score=session.max_score,
        percentage=session.percentage,
        total_passed_scored=total_passed,
        total_failed_scored=total_failed,
        question_results=breakdowns,
    )


@router.get("/active", response_model=TestSessionResponse | None)
def get_active_test(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = (
        db.query(TestSession)
        .options(joinedload(TestSession.session_questions))
        .filter(TestSession.user_id == current_user.id, TestSession.status == "in_progress")
        .order_by(TestSession.started_at.desc())
        .first()
    )
    if not session:
        return None
    session = _sync_expiry_if_needed(db, session)
    if session.status != "in_progress":
        return None
    return _build_test_session_response(db, session)


@router.post("/start", response_model=TestSessionResponse, status_code=status.HTTP_201_CREATED)
def start_random_test(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Expire any stale active sessions first
    active_sessions = (
        db.query(TestSession)
        .filter(TestSession.user_id == current_user.id, TestSession.status == "in_progress")
        .all()
    )
    for act in active_sessions:
        _sync_expiry_if_needed(db, act)
        if act.status == "in_progress":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"You already have an active test session (#{act.id}). Please resume or submit it first.",
            )

    published_questions = (
        db.query(Question)
        .options(joinedload(Question.author))
        .filter(Question.status == "published")
        .all()
    )
    required_count = settings.QUESTIONS_PER_TEST
    if len(published_questions) < required_count:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"At least {required_count} published questions are required to start a test (currently {len(published_questions)}).",
        )

    # Prefer questions not recently attempted by this user
    recent_q_ids = {
        row[0]
        for row in db.query(TestSessionQuestion.question_id)
        .join(TestSession, TestSession.id == TestSessionQuestion.test_session_id)
        .filter(TestSession.user_id == current_user.id)
        .order_by(TestSession.started_at.desc())
        .limit(15)
        .all()
    }
    fresh = [q for q in published_questions if q.id not in recent_q_ids]
    attempted = [q for q in published_questions if q.id in recent_q_ids]
    random.shuffle(fresh)
    random.shuffle(attempted)
    selected = (fresh + attempted)[:required_count]
    random.shuffle(selected)

    now = datetime.now(timezone.utc)
    duration = settings.DEFAULT_TEST_DURATION_MINUTES
    expires = now + timedelta(minutes=duration)

    session = TestSession(
        user_id=current_user.id,
        duration_minutes=duration,
        started_at=now,
        expires_at=expires,
        status="in_progress",
        total_score=0,
        max_score=required_count * 5,
        percentage=0.0,
        time_taken_seconds=0,
    )
    db.add(session)
    db.flush()

    for idx, q in enumerate(selected, start=1):
        qv = get_version_for_question(db, q)
        db.add(
            TestSessionQuestion(
                test_session_id=session.id,
                question_id=q.id,
                question_version_id=qv.id,
                order_index=idx,
                best_score=0,
            )
        )

    db.commit()
    db.refresh(session)
    return _build_test_session_response(db, session)


@router.get("/history", response_model=List[TestHistoryItem])
def get_test_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Sync any expired active sessions first
    in_prog = (
        db.query(TestSession)
        .filter(TestSession.user_id == current_user.id, TestSession.status == "in_progress")
        .all()
    )
    for s in in_prog:
        _sync_expiry_if_needed(db, s)

    sessions = (
        db.query(TestSession)
        .options(joinedload(TestSession.session_questions))
        .filter(
            TestSession.user_id == current_user.id,
            TestSession.status.in_(["completed", "timed_out"]),
        )
        .order_by(TestSession.started_at.desc())
        .all()
    )
    return [
        TestHistoryItem(
            id=s.id,
            started_at=s.started_at,
            submitted_at=s.submitted_at,
            status=s.status,
            total_score=s.total_score,
            max_score=s.max_score,
            percentage=s.percentage,
            time_taken_seconds=s.time_taken_seconds,
            question_count=len(s.session_questions),
        )
        for s in sessions
    ]


@router.get("/{test_id}", response_model=TestSessionResponse)
def get_test_session(
    test_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = (
        db.query(TestSession)
        .options(joinedload(TestSession.session_questions))
        .filter(TestSession.id == test_id, TestSession.user_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Test session not found")

    session = _sync_expiry_if_needed(db, session)
    return _build_test_session_response(db, session)


@router.post("/{test_id}/submit", response_model=TestResultSummary)
def submit_test_session(
    test_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = (
        db.query(TestSession)
        .options(joinedload(TestSession.session_questions))
        .filter(TestSession.id == test_id, TestSession.user_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Test session not found")

    if session.status == "in_progress":
        session = _finalize_test_session(db, session)

    return _build_test_result_summary(session)


@router.get("/{test_id}/results", response_model=TestResultSummary)
def get_test_results(
    test_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = (
        db.query(TestSession)
        .options(joinedload(TestSession.session_questions))
        .filter(TestSession.id == test_id, TestSession.user_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Test session not found")

    session = _sync_expiry_if_needed(db, session)
    if session.status == "in_progress":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Test session is still in progress. Submit it to view final results.",
        )
    return _build_test_result_summary(session)
