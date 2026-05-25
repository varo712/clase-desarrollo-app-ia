from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field

OcrEngine = Literal["auto", "tesseract", "vlm"]


class ExtractedEntitySchema(BaseModel):
    id: str
    type: str
    value: str
    context: str
    confidence: float = Field(ge=0.0, le=1.0)
    page_number: int


class PdfJobResponse(BaseModel):
    job_id: str
    filename: str
    status: str  # pending | processing | done | failed
    ocr_engine: Optional[str] = None
    error_message: Optional[str] = None
    entities: list[ExtractedEntitySchema] = []
    page_count: Optional[int] = None
    processed_at: Optional[datetime] = None
