from pydantic import BaseModel


class LeaderboardEntry(BaseModel):
    rank: int
    user_id: int
    username: str
    full_name: str
    total_marks_earned: int
    tests_attempted: int
    average_score: float
    questions_contributed: int
