from fastapi import Depends, FastAPI

from app.database import get_db

app = FastAPI(title="Movie Library")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/health/db")
def health_db(conn=Depends(get_db)):
    with conn.cursor() as cur:
        cur.execute("SELECT 1 AS ok")
        return cur.fetchone()


@app.get("/ping")
def ping():
    return {"ok": True}