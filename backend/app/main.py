from fastapi import FastAPI

from app.routes import router

app = FastAPI(title="Müll-Dashboard API")
app.include_router(router)


@app.get("/health")
def health():
    return {"status": "ok"}
