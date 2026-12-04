from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import admin, auth, leaderboard, questions, submissions, tests
from app.core.config import BASE_DIR, settings
from app.database.seed import seed_initial_data
from app.database.session import Base, SessionLocal, engine
from app.judge import get_judge_health
from app.judge.windows_sandbox import harden_sensitive_path
import app.models  # noqa: F401


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()

    for name in ("c_arena.db", "c_arena.db-wal", "c_arena.db-shm", ".env", "requirements.txt"):
        harden_sensitive_path(BASE_DIR / name)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="C-Arena Collaborative C Programming Practice & Assessment Platform",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix=settings.API_PREFIX)
app.include_router(questions.router, prefix=settings.API_PREFIX)
app.include_router(tests.router, prefix=settings.API_PREFIX)
app.include_router(submissions.router, prefix=settings.API_PREFIX)
app.include_router(leaderboard.router, prefix=settings.API_PREFIX)
app.include_router(admin.router, prefix=settings.API_PREFIX)


@app.get(f"{settings.API_PREFIX}/health")
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "judge": get_judge_health(),
    }
