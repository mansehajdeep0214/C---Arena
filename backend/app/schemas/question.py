from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, Field, field_validator, model_validator


DifficultyType = Literal["Easy", "Medium", "Hard"]


class TestCaseInput(BaseModel):
    case_number: int = Field(..., ge=1, le=6)
    input_data: str
    expected_output: str

    @field_validator("expected_output")
    @classmethod
    def expected_output_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Expected output cannot be empty")
        return v


class TestCaseAdminView(BaseModel):
    id: int
    case_number: int
    input_data: str
    expected_output: str
    is_hidden: bool
    marks: int

    model_config = {"from_attributes": True}


class TestCasePublicView(BaseModel):
    """Public / test-taker view: NEVER exposes hidden test case inputs or expected outputs."""
    case_number: int
    is_hidden: bool
    marks: int
    input_data: Optional[str] = None
    expected_output: Optional[str] = None


class QuestionCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    problem_statement: str = Field(..., min_length=10)
    input_format: str = Field(..., min_length=2)
    output_format: str = Field(..., min_length=2)
    constraints: str = Field(..., min_length=2)
    sample_input: str = Field(...)
    sample_output: str = Field(..., min_length=1)
    explanation: str = Field(..., min_length=2)
    difficulty: DifficultyType
    topic: str = Field(..., min_length=2, max_length=60)
    test_cases: List[TestCaseInput]

    @model_validator(mode="after")
    def validate_six_test_cases(self) -> "QuestionCreate":
        if len(self.test_cases) != 6:
            raise ValueError("Every question must have exactly 6 test cases")
        numbers = sorted(tc.case_number for tc in self.test_cases)
        if numbers != [1, 2, 3, 4, 5, 6]:
            raise ValueError("Test cases must be numbered 1 through 6 without duplicates")
        return self


class QuestionUpdate(QuestionCreate):
    pass


class ValidateSolutionRequest(BaseModel):
    source_code: str = Field(..., min_length=10, max_length=65536)


class QuestionSummary(BaseModel):
    id: int
    title: str
    difficulty: str
    topic: str
    status: str
    current_version: int
    author_username: str
    created_at: datetime
    published_at: Optional[datetime] = None


class QuestionContributionSummary(QuestionSummary):
    attempts: int
    average_score: float
    is_validated_by_author: bool
    rejection_reason: Optional[str] = None


class QuestionDetailPublic(BaseModel):
    id: int
    version_id: int
    version_number: int
    title: str
    problem_statement: str
    input_format: str
    output_format: str
    constraints: str
    sample_input: str
    sample_output: str
    explanation: str
    difficulty: str
    topic: str
    status: str
    author_id: int
    author_username: str
    created_at: datetime
    published_at: Optional[datetime] = None
    visible_test_case: Optional[TestCasePublicView] = None
    test_cases_meta: List[TestCasePublicView] = []


class QuestionDetailAuthorOrAdmin(QuestionDetailPublic):
    rejection_reason: Optional[str] = None
    is_validated_by_author: bool
    test_cases: List[TestCaseAdminView] = []


class ReportCreateRequest(BaseModel):
    reason: str = Field(..., min_length=3, max_length=120)
    details: Optional[str] = Field(default=None, max_length=2000)
