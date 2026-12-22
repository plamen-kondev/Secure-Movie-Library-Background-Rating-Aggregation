from fastapi import FastAPI

app = FastAPI(title="Movie Library")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ping")
def ping():
    return {"ok": True}