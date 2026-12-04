from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.tests import _sync_expiry_if_needed
from app.database.session import get_db
from app.judge import JudgeSandboxError, evaluate_c_submission
from app.judge.engine import JudgeExecutionResult, TestCaseSpec
from app.models.models import (
    Question,
    QuestionVersion,
    Submission,
    SubmissionResult,
    TestSession,
    TestSessionQuestion,
    User,
)
from app.schemas.submission import (
    CaseEvaluationPublic,
    RunCodeRequest,
    SubmissionEvaluationResponse,
    SubmitCodeRequest,
)
from app.services.question_service import get_version_for_question


router = APIRouter(prefix="/submissions", tags=["Submissions"])


def _resolve_target_version(
    db: Session,
    user: User,
    question_id: int,
    test_session_id: Optional[int],
) -> tuple[Question, QuestionVersion, Optional[TestSessionQuestion]]:
    if test_session_id is not None:
        session = (
            db.query(TestSession)
            .filter(TestSession.id == test_session_id, TestSession.user_id == user.id)
            .first()
        )
        if not session:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Test session not found")
        session = _sync_expiry_if_needed(db, session)
        if session.status != "in_progress":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Test session has already ended",
            )
        tsq = (
            db.query(TestSessionQuestion)
            .filter(
                TestSessionQuestion.test_session_id == session.id,
                TestSessionQuestion.question_id == question_id,
            )
            .first()
        )
        if not tsq:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Question does not belong to this test session",
            )
        return tsq.question, tsq.question_version, tsq

    question = (
        db.query(Question)
        .filter(Question.id == question_id, Question.status != "removed")
        .first()
    )
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")
    if question.status != "published" and question.author_id != user.id and user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Question is not published")
    qv = get_version_for_question(db, question)
    return question, qv, None


def _to_safe_case_list(
    eval_res: JudgeExecutionResult,
    qv: QuestionVersion,
) -> List[CaseEvaluationPublic]:
    """
    CRITICAL SECURITY BOUNDARY:
    NEVER expose input_data, expected_output, actual_output, or stderr for hidden test cases (1-5).
    Only TC6 (visible, 0 marks) exposes sample I/O and actual output.
    """
    tc_map = {tc.case_number: tc for tc in qv.test_cases}
    out: List[CaseEvaluationPublic] = []
    for c in eval_res.cases:
        tc = tc_map[c.case_number]
        is_visible = not c.is_hidden and c.case_number == 6
        out.append(
            CaseEvaluationPublic(
                case_number=c.case_number,
                is_hidden=c.is_hidden,
                passed=c.passed,
                status=c.status,
                marks_awarded=c.marks_awarded if c.case_number <= 5 else 0,
                execution_time_ms=c.execution_time_ms,
                input_data=tc.input_data if is_visible else None,
                expected_output=tc.expected_output if is_visible else None,
                actual_output=c.actual_output if is_visible else None,
                stderr=c.stderr if is_visible else None,
            )
        )
    return out


def _run_judge_on_version(source_code: str, qv: QuestionVersion) -> JudgeExecutionResult:
    if len(qv.test_cases) != 6:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question test cases are incomplete",
        )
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
        return evaluate_c_submission(source_code, specs)
    except JudgeSandboxError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.post("/run", response_model=SubmissionEvaluationResponse)
def run_code(
    payload: RunCodeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    question, qv, _ = _resolve_target_version(
        db, current_user, payload.question_id, payload.test_session_id
    )
    eval_res = _run_judge_on_version(payload.source_code, qv)

    return SubmissionEvaluationResponse(
        submission_id=None,
        question_id=question.id,
        mode="run",
        status=eval_res.status,
        score=eval_res.score,
        passed_scored_count=eval_res.passed_scored_count,
        failed_scored_count=eval_res.failed_scored_count,
        tc6_passed=eval_res.tc6_passed,
        compile_output=eval_res.compile_output,
        execution_time_ms=eval_res.execution_time_ms,
        created_at=datetime.now(timezone.utc),
        cases=_to_safe_case_list(eval_res, qv),
    )


@router.post("/submit", response_model=SubmissionEvaluationResponse, status_code=status.HTTP_201_CREATED)
def submit_code(
    payload: SubmitCodeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    question, qv, tsq = _resolve_target_version(
        db, current_user, payload.question_id, payload.test_session_id
    )
    eval_res = _run_judge_on_version(payload.source_code, qv)

    mode = "test" if tsq is not None else "submit"
    sub = Submission(
        user_id=current_user.id,
        question_id=question.id,
        question_version_id=qv.id,
        test_session_id=tsq.test_session_id if tsq else None,
        mode=mode,
        source_code=payload.source_code,
        status=eval_res.status,
        score=eval_res.score,
        passed_scored_count=eval_res.passed_scored_count,
        failed_scored_count=eval_res.failed_scored_count,
        tc6_passed=eval_res.tc6_passed,
        compile_output=eval_res.compile_output,
        execution_time_ms=eval_res.execution_time_ms,
    )
    db.add(sub)
    db.flush()

    for c in eval_res.cases:
        db.add(
            SubmissionResult(
                submission_id=sub.id,
                test_case_id=c.test_case_id,
                case_number=c.case_number,
                passed=c.passed,
                status=c.status,
                marks_awarded=c.marks_awarded if c.case_number <= 5 else 0,
                execution_time_ms=c.execution_time_ms,
                visible_actual_output=c.actual_output if not c.is_hidden else None,
                visible_stderr=c.stderr if not c.is_hidden else None,
            )
        )

    if tsq is not None:
        tsq.latest_submission_id = sub.id
        tsq.best_score = max(tsq.best_score, eval_res.score)

    db.commit()
    db.refresh(sub)

    return SubmissionEvaluationResponse(
        submission_id=sub.id,
        question_id=question.id,
        mode=mode,
        status=sub.status,
        score=sub.score,
        passed_scored_count=sub.passed_scored_count,
        failed_scored_count=sub.failed_scored_count,
        tc6_passed=sub.tc6_passed,
        compile_output=sub.compile_output,
        execution_time_ms=sub.execution_time_ms,
        created_at=sub.created_at,
        cases=_to_safe_case_list(eval_res, qv),
        source_code=sub.source_code,
    )


@router.get("/question/{question_id}", response_model=List[SubmissionEvaluationResponse])
def get_my_question_submissions(
    question_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    subs = (
        db.query(Submission)
        .filter(
            Submission.user_id == current_user.id,
            Submission.question_id == question_id,
        )
        .order_by(Submission.created_at.desc())
        .limit(20)
        .all()
    )

    responses: List[SubmissionEvaluationResponse] = []
    for s in subs:
        tc_map = {tc.case_number: tc for tc in s.question_version.test_cases}
        cases_out: List[CaseEvaluationPublic] = []
        for r in sorted(s.results, key=lambda x: x.case_number):
            tc = tc_map.get(r.case_number)
            is_visible = tc is not None and not tc.is_hidden and r.case_number == 6
            cases_out.append(
                CaseEvaluationPublic(
                    case_number=r.case_number,
                    is_hidden=tc.is_hidden if tc else (r.case_number <= 5),
                    passed=r.passed,
                    status=r.status,
                    marks_awarded=r.marks_awarded if r.case_number <= 5 else 0,
                    execution_time_ms=r.execution_time_ms,
                    input_data=tc.input_data if is_visible else None,
                    expected_output=tc.expected_output if is_visible else None,
                    actual_output=r.visible_actual_output if is_visible else None,
                    stderr=r.visible_stderr if is_visible else None,
                )
            )
        responses.append(
            SubmissionEvaluationResponse(
                submission_id=s.id,
                question_id=s.question_id,
                mode=s.mode,
                status=s.status,
                score=s.score,
                passed_scored_count=s.passed_scored_count,
                failed_scored_count=s.failed_scored_count,
                tc6_passed=s.tc6_passed,
                compile_output=s.compile_output,
                execution_time_ms=s.execution_time_ms,
                created_at=s.created_at,
                cases=cases_out,
                source_code=s.source_code,
            )
        )
    return responses
