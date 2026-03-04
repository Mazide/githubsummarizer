import logging

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.models.schemas import SummarizeRequest, SummarizeResponse
from app.services.github_client import GitHubAPIError
from app.services.summarizer import summarize_repo

log = logging.getLogger(__name__)
router = APIRouter()


def _error(status_code: int, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"status": "error", "message": message},
    )


@router.post("/summarize", response_model=SummarizeResponse)
def summarize(req: SummarizeRequest) -> SummarizeResponse | JSONResponse:
    try:
        return summarize_repo(str(req.github_url))
    except GitHubAPIError as e:
        return _error(e.status_code, str(e))
    except ValueError as e:
        return _error(400, str(e))
    except RuntimeError as e:
        return _error(503, str(e))
    except Exception:
        log.exception("unexpected error")
        return _error(500, "Internal server error")
