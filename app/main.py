from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI

from app.database import get_db, init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()  
    yield      

app = FastAPI(title="Movie Library", lifespan=lifespan)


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