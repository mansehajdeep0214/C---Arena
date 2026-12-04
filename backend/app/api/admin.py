from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_admin
from app.database.session import get_db
from app.models.models import Question, Report, Submission, TestSessionQuestion, User
from app.schemas.admin import ModerationQuestionItem, RejectQuestionRequest, ReportItem
from app.services.question_service import get_version_for_question


router = APIRouter(prefix="/admin", tags=["Admin Moderation"])


class ResolveReportRequest(BaseModel):
    action: str  # "dismiss" | "remove_question"


@router.get("/questions", response_model=List[ModerationQuestionItem])
def list_moderation_questions(
    status_filter: Optional[str] = Query(default="pending", alias="status"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    query = db.query(Question).options(joinedload(Question.author))
    if status_filter and status_filter != "all":
        query = query.filter(Question.status == status_filter)
    else:
        query = query.filter(Question.status != "removed")

    questions = query.order_by(Question.updated_at.desc()).all()
    return [
        ModerationQuestionItem(
            id=q.id,
            title=q.title,
            difficulty=q.difficulty,
            topic=q.topic,
            status=q.status,
            current_version=q.current_version,
            author_id=q.author_id,
            author_username=q.author.username,
            is_validated_by_author=q.is_validated_by_author,
            rejection_reason=q.rejection_reason,
            created_at=q.created_at,
            updated_at=q.updated_at,
        )
        for q in questions
    ]


@router.post("/questions/{question_id}/approve")
def approve_question(
    question_id: int,
    admin_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    question = (
        db.query(Question)
        .filter(Question.id == question_id, Question.status != "removed")
        .first()
    )
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")

    if question.author_id == admin_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Contributors cannot approve their own questions.",
        )

    qv = get_version_for_question(db, question)
    if len(qv.test_cases) != 6:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question cannot be approved without all 6 test cases.",
        )

    question.status = "published"
    question.rejection_reason = None
    question.published_at = datetime.now(timezone.utc)
    question.updated_at = datetime.now(timezone.utc)
    db.commit()

    return {"id": question.id, "status": "published", "message": "Question approved and published to the pool."}


@router.post("/questions/{question_id}/reject")
def reject_question(
    question_id: int,
    payload: RejectQuestionRequest,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    question = (
        db.query(Question)
        .filter(Question.id == question_id, Question.status != "removed")
        .first()
    )
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")

    question.status = "rejected"
    question.rejection_reason = payload.reason.strip()
    question.updated_at = datetime.now(timezone.utc)
    db.commit()

    return {"id": question.id, "status": "rejected", "message": "Question rejected with feedback."}


@router.delete("/questions/{question_id}")
def admin_remove_question(
    question_id: int,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    question = (
        db.query(Question)
        .filter(Question.id == question_id, Question.status != "removed")
        .first()
    )
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")

    has_history = (
        db.query(TestSessionQuestion).filter(TestSessionQuestion.question_id == question.id).first() is not None
        or db.query(Submission).filter(Submission.question_id == question.id).first() is not None
    )
    if has_history:
        question.status = "removed"
        db.commit()
        return {"message": "Question removed from active pool (history preserved)."}

    db.delete(question)
    db.commit()
    return {"message": "Question permanently deleted."}


@router.get("/reports", response_model=List[ReportItem])
def list_reports(
    status_filter: Optional[str] = Query(default="open", alias="status"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    query = db.query(Report).options(joinedload(Report.question), joinedload(Report.reporter))
    if status_filter and status_filter != "all":
        query = query.filter(Report.status == status_filter)
    reports = query.order_by(Report.created_at.desc()).all()
    return [
        ReportItem(
            id=r.id,
            question_id=r.question_id,
            question_title=r.question.title,
            reporter_username=r.reporter.username,
            reason=r.reason,
            details=r.details,
            status=r.status,
            created_at=r.created_at,
        )
        for r in reports
    ]


@router.post("/reports/{report_id}/resolve")
def resolve_report(
    report_id: int,
    payload: ResolveReportRequest,
    admin_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")

    if payload.action not in ("dismiss", "remove_question"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid resolution action")

    now = datetime.now(timezone.utc)
    if payload.action == "remove_question":
        q = db.query(Question).filter(Question.id == report.question_id).first()
        if q:
            q.status = "removed"
            q.updated_at = now
        report.status = "resolved"
    else:
        report.status = "dismissed"

    report.resolved_at = now
    report.resolved_by = admin_user.id
    db.commit()
    return {"id": report.id, "status": report.status}
