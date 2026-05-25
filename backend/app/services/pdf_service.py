"""PDF text extraction and entity extraction pipeline (synchronous — runs inside Celery)."""

from __future__ import annotations

import base64
import io
import json
import logging
import re
from typing import Literal

import httpx
import pdfplumber
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from pdf2image import convert_from_path
from pydantic import BaseModel, Field

from app.core.config import settings

logger = logging.getLogger(__name__)

OcrEngine = Literal["auto", "tesseract", "vlm"]

# ---------------------------------------------------------------------------
# Text extraction
# ---------------------------------------------------------------------------


def extract_text_pdfplumber(pdf_path: str) -> list[tuple[int, str]]:
    """Extract text from each page using pdfplumber. Returns [(page_num, text)]."""
    pages: list[tuple[int, str]] = []
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            pages.append((i, text))
    return pages


def _needs_ocr(pages: list[tuple[int, str]]) -> bool:
    """Return True when more than 50% of pages have fewer than 20 chars of text."""
    if not pages:
        return True
    sparse = sum(1 for _, text in pages if len(text.strip()) < 20)
    return sparse / len(pages) > 0.5


def ocr_tesseract(pdf_path: str) -> list[tuple[int, str]]:
    """OCR using Tesseract (requires tesseract-ocr + poppler-utils installed on the host)."""
    import pytesseract  # local import — optional dependency

    images = convert_from_path(pdf_path, dpi=200)
    pages: list[tuple[int, str]] = []
    for i, img in enumerate(images, start=1):
        text = str(
            pytesseract.image_to_string(img, lang="spa+eng", output_type=pytesseract.Output.STRING)
        )
        pages.append((i, text))
    return pages


def ocr_vlm(pdf_path: str, model: str) -> list[tuple[int, str]]:
    """OCR using a multimodal VLM served by Ollama (OpenAI-compatible API)."""
    images = convert_from_path(pdf_path, dpi=150)
    pages: list[tuple[int, str]] = []
    for i, img in enumerate(images, start=1):
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        b64 = base64.b64encode(buf.getvalue()).decode()
        payload = {
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                        {
                            "type": "text",
                            "text": (
                                "Extract all text from this document page. "
                                "Return only the raw text, preserving paragraph structure."
                            ),
                        },
                    ],
                }
            ],
        }
        resp = httpx.post(
            f"{settings.LLM_BASE_URL}/chat/completions",
            json=payload,
            headers={"Authorization": f"Bearer {settings.LLM_API_KEY}"},
            timeout=120,
        )
        resp.raise_for_status()
        text = resp.json()["choices"][0]["message"]["content"]
        pages.append((i, text))
    return pages


def get_page_texts(pdf_path: str, ocr_engine: OcrEngine) -> tuple[list[tuple[int, str]], str]:
    """
    Orchestrate text extraction.
    Returns (pages, actual_engine_used).
    """
    if ocr_engine == "tesseract":
        return ocr_tesseract(pdf_path), "tesseract"

    if ocr_engine == "vlm":
        return ocr_vlm(pdf_path, settings.VLM_OCR_MODEL), "vlm"

    # auto: try pdfplumber first, fall back to tesseract if mostly images
    pages = extract_text_pdfplumber(pdf_path)
    if _needs_ocr(pages):
        logger.info("PDF appears to be scanned — falling back to Tesseract OCR")
        pages = ocr_tesseract(pdf_path)
        return pages, "tesseract"
    return pages, "pdfplumber"


# ---------------------------------------------------------------------------
# Entity extraction with LLM
# ---------------------------------------------------------------------------

_SYSTEM_PROMPT = """\
Eres un asistente preciso de extracción de entidades.
Dado un texto de documento y una lista de tipos de entidad, extrae todas las instancias encontradas.

Responde ÚNICAMENTE con un objeto JSON válido con esta estructura, sin texto adicional:
{{"entities": [{{"type": "...", "value": "...", "context": "...", "confidence": 0.95,
"page_number": 1}}]}}

Reglas:
- Extrae solo entidades que coincidan exactamente con los tipos dados.
- Usa el nombre exacto del tipo tal como aparece en la lista proporcionada.
- Mantén el contexto en la frase o fragmento que contiene la entidad (máx. 200 caracteres).
- Asigna confianza 0.0–1.0 según tu certeza.
- Si no encuentras entidades de ningún tipo, devuelve: {{"entities": []}}
- No repitas la misma combinación entidad+tipo en la misma página."""

_HUMAN_TEMPLATE = """\
Tipos de entidad a extraer: {entity_types}

Páginas del documento:
{page_texts}

Responde solo con el JSON. No incluyas explicaciones ni bloques de código."""


class _EntityInstance(BaseModel):
    type: str = Field(description="Tipo de entidad, exactamente como aparece en la lista")
    value: str = Field(description="Valor de la entidad extraída")
    context: str = Field(description="Frase o fragmento que contiene la entidad (máx. 200 chars)")
    confidence: float = Field(ge=0.0, le=1.0, description="Confianza de extracción 0–1")
    page_number: int = Field(description="Número de página donde se encontró la entidad")


class _ExtractionResult(BaseModel):
    entities: list[_EntityInstance]


def _build_page_block(pages: list[tuple[int, str]]) -> str:
    return "\n\n".join(f"--- Página {num} ---\n{text}" for num, text in pages)


_FENCE_RE = re.compile(r"^```(?:json)?\s*\n?(.*?)\n?```\s*$", re.DOTALL)


def _parse_llm_json(raw: str) -> _ExtractionResult:
    """
    Parse the LLM response into _ExtractionResult.
    Handles models that wrap output in ```json ... ``` fences,
    and models that return a bare array instead of {"entities": [...]}.
    """
    text = raw.strip()
    m = _FENCE_RE.match(text)
    if m:
        text = m.group(1).strip()

    data = json.loads(text)
    # Some models return a bare array instead of {"entities": [...]}
    if isinstance(data, list):
        data = {"entities": data}
    return _ExtractionResult.model_validate(data)


def extract_entities_with_llm(
    pages: list[tuple[int, str]],
    entity_types: list[str],
) -> list[dict]:
    """
    Call the LLM to extract named entities from text pages.
    Processes in batches of 5 pages to stay within the context window.
    Returns a list of dicts matching ExtractedEntitySchema fields (without 'id').
    """
    llm = ChatOpenAI(
        base_url=settings.LLM_BASE_URL,
        api_key=settings.LLM_API_KEY,
        model=settings.LLM_MODEL_NAME,
        temperature=0.0,
    )
    prompt = ChatPromptTemplate.from_messages(
        [("system", _SYSTEM_PROMPT), ("human", _HUMAN_TEMPLATE)]
    )
    chain = prompt | llm  # plain string output — parsed manually below

    batch_size = 5
    all_entities: list[dict] = []

    for batch_start in range(0, len(pages), batch_size):
        batch = pages[batch_start : batch_start + batch_size]
        page_block = _build_page_block(batch)
        try:
            response = chain.invoke(
                {
                    "entity_types": ", ".join(entity_types),
                    "page_texts": page_block,
                }
            )
            result = _parse_llm_json(response.content)  # type: ignore[union-attr]
            for e in result.entities:
                all_entities.append(e.model_dump())
        except Exception:
            logger.exception(
                "LLM entity extraction failed for batch starting at page %d", batch_start + 1
            )
            # Continue with remaining batches even if one fails

    return all_entities
