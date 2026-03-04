from app.api.routes import router
from app.core.logging import configure_logging
from fastapi import FastAPI

configure_logging()

app = FastAPI(title="GitHub Repo Summarizer", version="1.0.0")
app.include_router(router)
