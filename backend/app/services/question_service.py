from typing import Optional
from sqlalchemy.orm import Session

from app.models.models import Question, QuestionVersion, TestCase
from app.schemas.question import (
    QuestionDetailAuthorOrAdmin,
    QuestionDetailPublic,
    TestCaseAdminView,
    TestCaseInput,
    TestCasePublicView,
)


def get_version_for_question(
    db: Session, question: Question, version_id: Optional[int] = None
) -> QuestionVersion:
    if version_id is not None:
        qv = (
            db.query(QuestionVersion)
            .filter(QuestionVersion.id == version_id, QuestionVersion.question_id == question.id)
            .first()
        )
        if qv:
            return qv

    qv = (
        db.query(QuestionVersion)
        .filter(
            QuestionVersion.question_id == question.id,
            QuestionVersion.version_number == question.current_version,
        )
        .first()
    )
    if not qv:
        qv = (
            db.query(QuestionVersion)
            .filter(QuestionVersion.question_id == question.id)
            .order_by(QuestionVersion.version_number.desc())
            .first()
        )
    return qv


def build_public_question_detail(question: Question, qv: QuestionVersion) -> QuestionDetailPublic:
    """
    Build a public-safe question detail response.
    NEVER includes hidden test cases (1-5) inputs or expected outputs.
    """
    tc6 = next((tc for tc in qv.test_cases if tc.case_number == 6 and not tc.is_hidden), None)
    visible_tc = (
        TestCasePublicView(
            case_number=tc6.case_number,
            is_hidden=False,
            marks=0,
            input_data=tc6.input_data,
            expected_output=tc6.expected_output,
        )
        if tc6
        else None
    )

    meta = [
        TestCasePublicView(
            case_number=tc.case_number,
            is_hidden=tc.is_hidden,
            marks=tc.marks,
            input_data=None if tc.is_hidden else tc.input_data,
            expected_output=None if tc.is_hidden else tc.expected_output,
        )
        for tc in sorted(qv.test_cases, key=lambda c: c.case_number)
    ]

    return QuestionDetailPublic(
        id=question.id,
        version_id=qv.id,
        version_number=qv.version_number,
        title=qv.title,
        problem_statement=qv.problem_statement,
        input_format=qv.input_format,
        output_format=qv.output_format,
        constraints=qv.constraints,
        sample_input=qv.sample_input,
        sample_output=qv.sample_output,
        explanation=qv.explanation,
        difficulty=qv.difficulty,
        topic=qv.topic,
        status=question.status,
        author_id=question.author_id,
        author_username=question.author.username,
        created_at=question.created_at,
        published_at=question.published_at,
        visible_test_case=visible_tc,
        test_cases_meta=meta,
    )


def build_manage_question_detail(question: Question, qv: QuestionVersion) -> QuestionDetailAuthorOrAdmin:
    pub = build_public_question_detail(question, qv)
    return QuestionDetailAuthorOrAdmin(
        **pub.model_dump(),
        rejection_reason=question.rejection_reason,
        is_validated_by_author=question.is_validated_by_author,
        test_cases=[
            TestCaseAdminView.model_validate(tc)
            for tc in sorted(qv.test_cases, key=lambda c: c.case_number)
        ],
    )


def create_test_cases_for_version(
    db: Session, question_version_id: int, test_cases_in: list[TestCaseInput]
) -> None:
    """
    Server-enforced rule:
    - Exactly 6 test cases (1..6)
    - TC 1..5: is_hidden=True, marks=1
    - TC 6:    is_hidden=False, marks=0
    """
    for tc_in in sorted(test_cases_in, key=lambda c: c.case_number):
        is_hidden = tc_in.case_number <= 5
        marks = 1 if is_hidden else 0
        db.add(
            TestCase(
                question_version_id=question_version_id,
                case_number=tc_in.case_number,
                input_data=tc_in.input_data,
                expected_output=tc_in.expected_output,
                is_hidden=is_hidden,
                marks=marks,
            )
        )
