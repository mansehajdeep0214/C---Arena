from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel

from app.schemas.question import QuestionDetailPublic


class TestQuestionState(BaseModel):
    order_index: int
    question_id: int
    question_version_id: int
    best_score: int
    answered: bool
    latest_submission_id: Optional[int] = None
    latest_source_code: Optional[str] = None
    question: QuestionDetailPublic


class TestSessionResponse(BaseModel):
    id: int
    status: str
    duration_minutes: int
    started_at: datetime
    expires_at: datetime
    submitted_at: Optional[datetime] = None
    total_score: int
    max_score: int
    percentage: float
    time_taken_seconds: int
    remaining_seconds: int
    questions: List[TestQuestionState]


class QuestionResultBreakdown(BaseModel):
    order_index: int
    question_id: int
    title: str
    difficulty: str
    topic: str
    score: int
    max_score: int = 5
    passed_scored_count: int
    failed_scored_count: int
    tc6_passed: Optional[bool] = None
    status: str
    latest_submission_id: Optional[int] = None
    source_code: Optional[str] = None


class TestResultSummary(BaseModel):
    id: int
    status: str
    started_at: datetime
    submitted_at: Optional[datetime] = None
    duration_minutes: int
    time_taken_seconds: int
    total_score: int
    max_score: int
    percentage: float
    total_passed_scored: int
    total_failed_scored: int
    question_results: List[QuestionResultBreakdown]


class TestHistoryItem(BaseModel):
    id: int
    started_at: datetime
    submitted_at: Optional[datetime] = None
    status: str
    total_score: int
    max_score: int
    percentage: float
    time_taken_seconds: int
    question_count: int
