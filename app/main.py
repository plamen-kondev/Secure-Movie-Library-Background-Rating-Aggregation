from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI

from app.database import get_db, init_db
from app.routers import movies
from app.errors import register_exception_handlers
from app.routers import auth


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()  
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
