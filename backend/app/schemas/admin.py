from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class RejectQuestionRequest(BaseModel):
    reason: str = Field(..., min_length=5, max_length=1000)


class ModerationQuestionItem(BaseModel):
    id: int
    title: str
    difficulty: str
    topic: str
    status: str
    current_version: int
    author_id: int
    author_username: str
    is_validated_by_author: bool
    rejection_reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class ReportItem(BaseModel):
    id: int
    question_id: int
    question_title: str
    reporter_username: str
    reason: str
    details: Optional[str] = None
    status: str
    created_at: datetime
