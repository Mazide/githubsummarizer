from app.api.routes import router
from app.core.logging import configure_logging
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

configure_logging()

app = FastAPI(title="GitHub Repo Summarizer", version="1.0.0")
app.include_router(router)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=400,
        content={"status": "error", "message": str(exc.errors()[0]["msg"])},
    )
