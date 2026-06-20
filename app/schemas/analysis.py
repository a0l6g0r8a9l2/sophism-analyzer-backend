from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class Severity(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


class Fallacy(BaseModel):
    timestamp: int = Field(..., ge=0)
    type: str = Field(..., max_length=100)
    category: str = Field(..., max_length=100)
    quote: str = Field(..., max_length=1000)
    label: str = Field(..., max_length=60)
    brief: str = Field(..., max_length=500)
    severity: Severity


class AnalysisCreate(BaseModel):
    link: str
    fallacies: list[Fallacy] = Field(..., max_length=200)
    summary: str = Field(..., max_length=1000)


class AnalysisResponse(BaseModel):
    video_id: str
    fallacies: list[Fallacy]
    summary: str
    created_at: datetime
    updated_at: datetime


class AnalysisSaveResponse(AnalysisResponse):
    created: bool
