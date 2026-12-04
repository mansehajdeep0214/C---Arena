from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class RunCodeRequest(BaseModel):
    question_id: int
    source_code: str = Field(..., min_length=1, max_length=65536)
    test_session_id: Optional[int] = None


class SubmitCodeRequest(BaseModel):
    question_id: int
    source_code: str = Field(..., min_length=1, max_length=65536)
    test_session_id: Optional[int] = None


class CaseEvaluationPublic(BaseModel):
    """Safe per-test-case response: NEVER exposes hidden test inputs/outputs."""
    case_number: int
    is_hidden: bool
    passed: bool
    status: str
    marks_awarded: int
    execution_time_ms: int
    # Populated ONLY for TC6 (visible test case)
    input_data: Optional[str] = None
    expected_output: Optional[str] = None
    actual_output: Optional[str] = None
    stderr: Optional[str] = None


class SubmissionEvaluationResponse(BaseModel):
    submission_id: Optional[int] = None
    question_id: int
    mode: str
    status: str
    score: int
    max_score: int = 5
    passed_scored_count: int
    failed_scored_count: int
    tc6_passed: bool
    compile_output: Optional[str] = None
    execution_time_ms: int
    created_at: Optional[datetime] = None
    cases: List[CaseEvaluationPublic]
    source_code: Optional[str] = None
