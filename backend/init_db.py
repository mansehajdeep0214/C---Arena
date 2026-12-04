from app.core.config import BASE_DIR
from app.database.seed import seed_initial_data
from app.database.session import Base, SessionLocal, engine
from app.judge.windows_sandbox import harden_sensitive_path
import app.models  # noqa: F401


def init_database() -> dict:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        res = seed_initial_data(db)
    finally:
        db.close()

    for name in ("c_arena.db", "c_arena.db-wal", "c_arena.db-shm", ".env", "requirements.txt"):
        harden_sensitive_path(BASE_DIR / name)

    return res


if __name__ == "__main__":
    result = init_database()
    print("Database initialization result:", result)
