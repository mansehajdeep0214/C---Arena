from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user
from app.database.session import get_db
from app.judge import JudgeSandboxError, evaluate_c_submission
from app.judge.engine import TestCaseSpec
from app.models.models import (
    Question,
    QuestionVersion,
    Report,
    Submission,
    TestSessionQuestion,
    User,
)
from app.schemas.question import (
    QuestionContributionSummary,
    QuestionCreate,
    QuestionDetailAuthorOrAdmin,
    QuestionDetailPublic,
    QuestionSummary,
    QuestionUpdate,
    ReportCreateRequest,
    ValidateSolutionRequest,
)
from app.schemas.submission import CaseEvaluationPublic, SubmissionEvaluationResponse
from app.services.question_service import (
    build_manage_question_detail,
    build_public_question_detail,
    create_test_cases_for_version,
    get_version_for_question,
)


router = APIRouter(prefix="/questions", tags=["Questions"])


@router.get("", response_model=List[QuestionSummary])
def list_published_questions(
    search: Optional[str] = Query(default=None),
    difficulty: Optional[str] = Query(default=None),
    topic: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    query = (
        db.query(Question)
        .options(joinedload(Question.author))
        .filter(Question.status == "published")
    )
    if search and search.strip():
        term = f"%{search.strip().lower()}%"
        query = query.filter(func.lower(Question.title).like(term))
    if difficulty and difficulty.strip() and difficulty != "All":
        query = query.filter(Question.difficulty == difficulty.strip())
    if topic and topic.strip() and topic != "All":
        query = query.filter(func.lower(Question.topic) == topic.strip().lower())

    questions = query.order_by(Question.published_at.desc(), Question.id.desc()).all()
    return [
        QuestionSummary(
            id=q.id,
            title=q.title,
            difficulty=q.difficulty,
            topic=q.topic,
            status=q.status,
            current_version=q.current_version,
            author_username=q.author.username,
            created_at=q.created_at,
            published_at=q.published_at,
        )
        for q in questions
    ]


@router.get("/topics", response_model=List[str])
def list_topics(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    rows = (
        db.query(Question.topic)
        .filter(Question.status == "published")
        .distinct()
        .order_by(Question.topic.asc())
        .all()
    )
    return [r[0] for r in rows]


@router.get("/mine", response_model=List[QuestionContributionSummary])
def list_my_contributions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    questions = (
        db.query(Question)
        .options(joinedload(Question.author))
        .filter(Question.author_id == current_user.id, Question.status != "removed")
        .order_by(Question.updated_at.desc())
        .all()
    )

    results: List[QuestionContributionSummary] = []
    for q in questions:
        subs = (
            db.query(Submission)
            .filter(
                Submission.question_id == q.id,
                Submission.mode.in_(["submit", "test"]),
            )
            .all()
        )
        attempts = len(subs)
        avg_score = round(sum(s.score for s in subs) / attempts, 2) if attempts > 0 else 0.0
        results.append(
            QuestionContributionSummary(
                id=q.id,
                title=q.title,
                difficulty=q.difficulty,
                topic=q.topic,
                status=q.status,
                current_version=q.current_version,
                author_username=q.author.username,
                created_at=q.created_at,
                published_at=q.published_at,
                attempts=attempts,
                average_score=avg_score,
                is_validated_by_author=q.is_validated_by_author,
                rejection_reason=q.rejection_reason,
            )
        )
    return results


@router.post("", response_model=QuestionDetailAuthorOrAdmin, status_code=status.HTTP_201_CREATED)
def create_question(
    payload: QuestionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    question = Question(
        author_id=current_user.id,
        title=payload.title.strip(),
        difficulty=payload.difficulty,
        topic=payload.topic.strip(),
        status="draft",
        current_version=1,
        is_validated_by_author=False,
    )
    db.add(question)
    db.flush()

    qv = QuestionVersion(
        question_id=question.id,
        version_number=1,
        title=payload.title.strip(),
        problem_statement=payload.problem_statement.strip(),
        input_format=payload.input_format.strip(),
        output_format=payload.output_format.strip(),
        constraints=payload.constraints.strip(),
        sample_input=payload.sample_input,
        sample_output=payload.sample_output,
        explanation=payload.explanation.strip(),
        difficulty=payload.difficulty,
        topic=payload.topic.strip(),
    )
    db.add(qv)
    db.flush()

    create_test_cases_for_version(db, qv.id, payload.test_cases)
    db.commit()
    db.refresh(question)
    db.refresh(qv)
    return build_manage_question_detail(question, qv)


@router.get("/{question_id}", response_model=QuestionDetailPublic)
def get_question_public(
    question_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    question = (
        db.query(Question)
        .options(joinedload(Question.author))
        .filter(Question.id == question_id, Question.status != "removed")
        .first()
    )
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")

    if question.status != "published":
        if question.author_id != current_user.id and current_user.role != "admin":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Question is not published")

    qv = get_version_for_question(db, question)
    return build_public_question_detail(question, qv)


@router.get("/{question_id}/manage", response_model=QuestionDetailAuthorOrAdmin)
def get_question_for_manage(
    question_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    question = (
        db.query(Question)
        .options(joinedload(Question.author))
        .filter(Question.id == question_id, Question.status != "removed")
        .first()
    )
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")

    if question.author_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    qv = get_version_for_question(db, question)
    return build_manage_question_detail(question, qv)


@router.put("/{question_id}", response_model=QuestionDetailAuthorOrAdmin)
def update_question(
    question_id: int,
    payload: QuestionUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    question = (
        db.query(Question)
        .options(joinedload(Question.author))
        .filter(Question.id == question_id, Question.status != "removed")
        .first()
    )
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")

    if question.author_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the author can edit this question")

    current_qv = get_version_for_question(db, question)

    # Check if this version has any test sessions or submissions attached
    has_history = (
        db.query(TestSessionQuestion).filter(TestSessionQuestion.question_version_id == current_qv.id).first() is not None
        or db.query(Submission).filter(Submission.question_version_id == current_qv.id).first() is not None
    )

    question.title = payload.title.strip()
    question.difficulty = payload.difficulty
    question.topic = payload.topic.strip()
    question.is_validated_by_author = False
    question.rejection_reason = None
    if question.status == "published" or question.status == "rejected":
        question.status = "draft"

    if has_history:
        # Preserve historical snapshot and create a brand-new version
        new_version_num = question.current_version + 1
        question.current_version = new_version_num
        new_qv = QuestionVersion(
            question_id=question.id,
            version_number=new_version_num,
            title=payload.title.strip(),
            problem_statement=payload.problem_statement.strip(),
            input_format=payload.input_format.strip(),
            output_format=payload.output_format.strip(),
            constraints=payload.constraints.strip(),
            sample_input=payload.sample_input,
            sample_output=payload.sample_output,
            explanation=payload.explanation.strip(),
            difficulty=payload.difficulty,
            topic=payload.topic.strip(),
        )
        db.add(new_qv)
        db.flush()
        create_test_cases_for_version(db, new_qv.id, payload.test_cases)
        target_qv = new_qv
    else:
        current_qv.title = payload.title.strip()
        current_qv.problem_statement = payload.problem_statement.strip()
        current_qv.input_format = payload.input_format.strip()
        current_qv.output_format = payload.output_format.strip()
        current_qv.constraints = payload.constraints.strip()
        current_qv.sample_input = payload.sample_input
        current_qv.sample_output = payload.sample_output
        current_qv.explanation = payload.explanation.strip()
        current_qv.difficulty = payload.difficulty
        current_qv.topic = payload.topic.strip()
        for existing_tc in list(current_qv.test_cases):
            db.delete(existing_tc)
        db.flush()
        create_test_cases_for_version(db, current_qv.id, payload.test_cases)
        target_qv = current_qv

    question.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(question)
    db.refresh(target_qv)
    return build_manage_question_detail(question, target_qv)


@router.post("/{question_id}/validate", response_model=SubmissionEvaluationResponse)
def validate_reference_solution(
    question_id: int,
    payload: ValidateSolutionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    question = (
        db.query(Question)
        .filter(Question.id == question_id, Question.status != "removed")
        .first()
    )
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")
    if question.author_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the contributor can validate this question")

    qv = get_version_for_question(db, question)
    if len(qv.test_cases) != 6:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Question must have exactly 6 test cases")

    specs = [
        TestCaseSpec(
            test_case_id=tc.id,
            case_number=tc.case_number,
            input_data=tc.input_data,
            expected_output=tc.expected_output,
            is_hidden=tc.is_hidden,
            marks=tc.marks,
        )
        for tc in qv.test_cases
    ]

    try:
        eval_res = evaluate_c_submission(payload.source_code, specs)
    except JudgeSandboxError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))

    all_passed = eval_res.status == "Accepted" and eval_res.score == 5 and eval_res.tc6_passed
    if all_passed:
        question.is_validated_by_author = True
        db.commit()

    # Author sees pass/fail for their own test cases during validation (without leaking if another user)
    tc_map = {tc.case_number: tc for tc in qv.test_cases}
    cases_out = [
        CaseEvaluationPublic(
            case_number=c.case_number,
            is_hidden=c.is_hidden,
            passed=c.passed,
            status=c.status,
            marks_awarded=c.marks_awarded,
            execution_time_ms=c.execution_time_ms,
            input_data=tc_map[c.case_number].input_data if not c.is_hidden else None,
            expected_output=tc_map[c.case_number].expected_output if not c.is_hidden else None,
            actual_output=c.actual_output,
            stderr=c.stderr,
        )
        for c in eval_res.cases
    ]

    return SubmissionEvaluationResponse(
        submission_id=None,
        question_id=question.id,
        mode="validate",
        status=eval_res.status,
        score=eval_res.score,
        passed_scored_count=eval_res.passed_scored_count,
        failed_scored_count=eval_res.failed_scored_count,
        tc6_passed=eval_res.tc6_passed,
        compile_output=eval_res.compile_output,
        execution_time_ms=eval_res.execution_time_ms,
        cases=cases_out,
    )


@router.post("/{question_id}/publish")
def submit_question_for_moderation(
    question_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    question = (
        db.query(Question)
        .filter(Question.id == question_id, Question.status != "removed")
        .first()
    )
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")
    if question.author_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the contributor can publish this question")

    qv = get_version_for_question(db, question)
    if len(qv.test_cases) != 6:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot publish: exactly 6 test cases are required",
        )
    for tc in qv.test_cases:
        if not tc.expected_output or not tc.expected_output.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Test case {tc.case_number} has an empty expected output",
            )

    if not question.is_validated_by_author:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please validate your reference C solution against all 6 test cases before publishing",
        )

    # Ordinary users always go through admin moderation (never self-approved)
    question.status = "pending"
    question.rejection_reason = None
    question.updated_at = datetime.now(timezone.utc)
    db.commit()

    return {
        "id": question.id,
        "status": question.status,
        "message": "Question submitted for admin moderation review.",
    }


@router.delete("/{question_id}")
def delete_question(
    question_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    question = (
        db.query(Question)
        .filter(Question.id == question_id, Question.status != "removed")
        .first()
    )
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")

    if question.author_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    has_history = (
        db.query(TestSessionQuestion).filter(TestSessionQuestion.question_id == question.id).first() is not None
        or db.query(Submission).filter(Submission.question_id == question.id).first() is not None
    )

    if has_history:
        # Preserve historical test sessions & submissions
        question.status = "removed"
        db.commit()
        return {"message": "Question archived from pool (historical test results preserved)."}

    db.delete(question)
    db.commit()
    return {"message": "Question deleted."}


@router.post("/{question_id}/report", status_code=status.HTTP_201_CREATED)
def report_question(
    question_id: int,
    payload: ReportCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    question = (
        db.query(Question)
        .filter(Question.id == question_id, Question.status == "published")
        .first()
    )
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Published question not found")

    report = Report(
        question_id=question.id,
        reporter_id=current_user.id,
        reason=payload.reason.strip(),
        details=payload.details.strip() if payload.details else None,
        status="open",
    )
    db.add(report)
    db.commit()
    return {"id": report.id, "message": "Report submitted to moderation team."}
