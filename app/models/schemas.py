from pydantic import BaseModel, HttpUrl, Field


class SummarizeRequest(BaseModel):
    github_url: HttpUrl = Field(..., description="Public GitHub repository URL")


class SummarizeResponse(BaseModel):
    summary: str
    technologies: list[str]
    structure: str
