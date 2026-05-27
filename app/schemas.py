from pydantic import BaseModel
from typing import List, Optional

class AskRequest(BaseModel):
    question: str
    top_k: Optional[int] = 5

class SourceChunk(BaseModel):
    content: str
    source: str
    page: Optional[int] = None

class AskResponse(BaseModel):
    question: str
    answer: str
    sources: List[SourceChunk]
    severity: Optional[str] = "UNKNOWN"

class IngestResponse(BaseModel):
    message: str
    chunks_created: int
    filename: str