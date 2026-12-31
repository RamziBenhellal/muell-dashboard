from fastapi import FastAPI

app = FastAPI(
    title="Muell Dashboard API", description="API for Muell Dashboard", version="1.0.0"
)


@app.get("/health")
def health():
    return {"status": "ok"}
