from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI

from app.database import connect, get_db, init_db
from app.routers import movies
from app.errors import register_exception_handlers
from app.routers import auth
from app.config import get_settings
from app.enums import Role
from app.repositories.users import UserRepository
from app.security import hash_password


def seed_admin():
    s = get_settings()
    if not s.admin_password:
        return
    conn = connect()
    try:
        users = UserRepository(conn)
        if users.get_by_username(s.admin_username) is None:
            users.create(s.admin_username, hash_password(s.admin_password), Role.ADMIN.value)
    finally:
        conn.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()  
    seed_admin()
    yield      

app = FastAPI(title="Movie Library", lifespan=lifespan)
register_exception_handlers(app)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ping")
def ping():
    return {"ok": True}


@app.get("/health/db")
def health_db(conn=Depends(get_db)):
    with conn.cursor() as cur:
        cur.execute("SELECT 1 AS ok")
        return cur.fetchone()


app.include_router(movies.router)
app.include_router(auth.router)
