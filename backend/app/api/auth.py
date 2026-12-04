from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import get_current_auth, get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.database.session import get_db
from app.models.models import Question, TestSession, User, UserSession
from app.schemas.auth import (
    ChangePasswordRequest,
    DashboardStatsResponse,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)


router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    existing_username = (
        db.query(User).filter(func.lower(User.username) == payload.username.lower()).first()
    )
    if existing_username:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username is already taken",
        )

    existing_email = (
        db.query(User).filter(func.lower(User.email) == payload.email.lower()).first()
    )
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered",
        )

    user = User(
        full_name=payload.full_name,
        username=payload.username,
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
        role="user",
    )
    db.add(user)
    db.flush()

    token, jti, expires_at = create_access_token(subject=str(user.id), role=user.role)
    db.add(UserSession(user_id=user.id, token_jti=jti, expires_at=expires_at))
    db.commit()
    db.refresh(user)

    return TokenResponse(
        access_token=token,
        expires_at=expires_at,
        user=UserResponse.model_validate(user),
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    ident = payload.username_or_email.strip().lower()
    user = (
        db.query(User)
        .filter((func.lower(User.username) == ident) | (func.lower(User.email) == ident))
        .first()
    )
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated",
        )

    token, jti, expires_at = create_access_token(subject=str(user.id), role=user.role)
    db.add(UserSession(user_id=user.id, token_jti=jti, expires_at=expires_at))
    db.commit()

    return TokenResponse(
        access_token=token,
        expires_at=expires_at,
        user=UserResponse.model_validate(user),
    )


@router.post("/logout")
def logout(
    auth: tuple[User, str] = Depends(get_current_auth),
    db: Session = Depends(get_db),
):
    user, jti = auth
    session = (
        db.query(UserSession)
        .filter(UserSession.token_jti == jti, UserSession.user_id == user.id)
        .first()
    )
    if session and session.revoked_at is None:
        session.revoked_at = datetime.now(timezone.utc)
        db.commit()
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return UserResponse.model_validate(current_user)


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    auth: tuple[User, str] = Depends(get_current_auth),
    db: Session = Depends(get_db),
):
    user, current_jti = auth
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )

    user.password_hash = hash_password(payload.new_password)

    # Revoke other active sessions while keeping the current session active
    now = datetime.now(timezone.utc)
    other_sessions = (
        db.query(UserSession)
        .filter(
            UserSession.user_id == user.id,
            UserSession.token_jti != current_jti,
            UserSession.revoked_at.is_(None),
        )
        .all()
    )
    for s in other_sessions:
        s.revoked_at = now

    db.commit()
    return {"message": "Password updated successfully"}


@router.get("/dashboard", response_model=DashboardStatsResponse)
def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    total_pool = db.query(Question).filter(Question.status == "published").count()

    completed_tests = (
        db.query(TestSession)
        .filter(
            TestSession.user_id == current_user.id,
            TestSession.status.in_(["completed", "timed_out"]),
        )
        .all()
    )
    tests_attempted = len(completed_tests)
    total_marks = sum(t.total_score for t in completed_tests)
    avg_score = round(total_marks / tests_attempted, 2) if tests_attempted > 0 else 0.0

    contributed = (
        db.query(Question)
        .filter(Question.author_id == current_user.id, Question.status != "removed")
        .count()
    )

    pending_mod = None
    if current_user.role == "admin":
        pending_mod = db.query(Question).filter(Question.status == "pending").count()

    return DashboardStatsResponse(
        total_questions_in_pool=total_pool,
        tests_attempted=tests_attempted,
        average_score=avg_score,
        total_marks_earned=total_marks,
        questions_contributed=contributed,
        pending_moderation_count=pending_mod,
    )
