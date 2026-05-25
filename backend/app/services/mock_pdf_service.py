import asyncio
import uuid
from datetime import datetime, timezone

from app.schemas.pdf import ExtractedEntitySchema, PdfJobResponse

# Static mock entities with generic string types (no enum dependency)
_GRANADA_ENTITIES: list[ExtractedEntitySchema] = [
    ExtractedEntitySchema(
        id="e01",
        type="LOCATION",
        value="Granada",
        context=(
            "La ciudad de Granada, capital de la provincia homónima en Andalucía, es "
            "conocida mundialmente por su legado nazarí."
        ),
        confidence=0.98,
        page_number=1,
    ),
    ExtractedEntitySchema(
        id="e02",
        type="MONUMENT",
        value="La Alhambra",
        context=(
            "La Alhambra es el conjunto monumental más visitado de España, con más de 2,5 "
            "millones de visitantes anuales."
        ),
        confidence=0.97,
        page_number=1,
    ),
    ExtractedEntitySchema(
        id="e03",
        type="LOCATION",
        value="Sierra Nevada",
        context=(
            "La Sierra Nevada, situada al sureste de Granada, alberga el punto más alto de "
            "la Península Ibérica."
        ),
        confidence=0.95,
        page_number=2,
    ),
    ExtractedEntitySchema(
        id="e04",
        type="MONUMENT",
        value="Catedral de Granada",
        context=(
            "La Catedral de Granada, construida sobre la antigua mezquita mayor, es un "
            "referente del Renacimiento español."
        ),
        confidence=0.93,
        page_number=2,
    ),
    ExtractedEntitySchema(
        id="e05",
        type="PERSON",
        value="Carlos V",
        context=(
            "El emperador Carlos V ordenó la construcción de su palacio dentro del recinto "
            "de la Alhambra en el siglo XVI."
        ),
        confidence=0.91,
        page_number=3,
    ),
    ExtractedEntitySchema(
        id="e06",
        type="PERSON",
        value="Isabel la Católica",
        context=(
            "Isabel la Católica eligió Granada como su lugar de descanso eterno; está "
            "enterrada en la Capilla Real junto a Fernando."
        ),
        confidence=0.96,
        page_number=3,
    ),
    ExtractedEntitySchema(
        id="e07",
        type="DATE",
        value="1492",
        context=(
            "En 1492, los Reyes Católicos completaron la Reconquista con la toma de Granada, "
            "el último reino musulmán."
        ),
        confidence=0.99,
        page_number=4,
    ),
    ExtractedEntitySchema(
        id="e08",
        type="EVENT",
        value="Reconquista",
        context=(
            "La Reconquista culminó en Granada con la rendición de Boabdil ante los Reyes "
            "Católicos el 2 de enero de 1492."
        ),
        confidence=0.97,
        page_number=4,
    ),
    ExtractedEntitySchema(
        id="e09",
        type="LOCATION",
        value="Sacromonte",
        context=(
            "El barrio del Sacromonte, famoso por sus cuevas habitadas y el arte flamenco "
            "gitano, es uno de los más singulares de Granada."
        ),
        confidence=0.88,
        page_number=5,
    ),
    ExtractedEntitySchema(
        id="e10",
        type="ORGANIZATION",
        value="Patronato de la Alhambra y el Generalife",
        context=(
            "El Patronato de la Alhambra y el Generalife gestiona el acceso y la "
            "conservación del conjunto monumental nazarí."
        ),
        confidence=0.92,
        page_number=5,
    ),
    ExtractedEntitySchema(
        id="e11",
        type="MONUMENT",
        value="El Generalife",
        context=(
            "El Generalife, palacio de veraneo de los sultanes nazaríes, destaca por sus "
            "jardines con fuentes y cipreses."
        ),
        confidence=0.94,
        page_number=6,
    ),
    ExtractedEntitySchema(
        id="e12",
        type="EVENT",
        value="Festival Internacional de Música y Danza de Granada",
        context=(
            "El Festival Internacional de Música y Danza de Granada se celebra cada "
            "junio-julio en los Palacios Nazaríes."
        ),
        confidence=0.86,
        page_number=7,
    ),
    ExtractedEntitySchema(
        id="e13",
        type="DATE",
        value="siglo XIV",
        context=(
            "La mayor parte de los Palacios Nazaríes fue construida durante el siglo XIV, "
            "bajo los reinados de Yusuf I y Muhammad V."
        ),
        confidence=0.89,
        page_number=8,
    ),
    ExtractedEntitySchema(
        id="e14",
        type="PERSON",
        value="Boabdil",
        context=(
            "Boabdil, último rey nazarí de Granada, entregó las llaves de la ciudad a los "
            "Reyes Católicos en 1492."
        ),
        confidence=0.94,
        page_number=8,
    ),
    ExtractedEntitySchema(
        id="e15",
        type="LOCATION",
        value="Albaicín",
        context=(
            "El barrio del Albaicín, declarado Patrimonio de la Humanidad por la UNESCO, "
            "conserva el trazado de la medina medieval."
        ),
        confidence=0.96,
        page_number=9,
    ),
    ExtractedEntitySchema(
        id="e16",
        type="ORGANIZATION",
        value="UNESCO",
        context=(
            "La UNESCO declaró la Alhambra, el Generalife y el Albaicín Patrimonio de la "
            "Humanidad en 1984 y 1994 respectivamente."
        ),
        confidence=0.98,
        page_number=9,
    ),
    ExtractedEntitySchema(
        id="e17",
        type="MONUMENT",
        value="Capilla Real",
        context=(
            "La Capilla Real, construida entre 1505 y 1517, alberga los sepulcros de los "
            "Reyes Católicos y sus herederos."
        ),
        confidence=0.91,
        page_number=10,
    ),
    ExtractedEntitySchema(
        id="e18",
        type="EVENT",
        value="Nochebuena Flamenca",
        context=(
            "La Nochebuena Flamenca es una de las celebraciones más emblemáticas del "
            "Sacromonte, con actuaciones en las cuevas."
        ),
        confidence=0.72,
        page_number=11,
    ),
]

# Map from canonical type name to mock entities of that type
_BY_TYPE: dict[str, list[ExtractedEntitySchema]] = {}
for _e in _GRANADA_ENTITIES:
    _BY_TYPE.setdefault(_e.type, []).append(_e)


def _filter_entities(entity_types: list[str]) -> list[ExtractedEntitySchema]:
    """Return mock entities matching any of the requested types (case-insensitive)."""
    upper = [t.upper() for t in entity_types]
    matched = [e for e in _GRANADA_ENTITIES if e.type.upper() in upper]
    if matched:
        return matched
    # If no match, synthesise one entity per requested type as a placeholder
    return [
        ExtractedEntitySchema(
            id=f"mock-{t.lower()}-1",
            type=t.upper(),
            value=f"Ejemplo de {t.lower()}",
            context=f"Entidad de ejemplo para el tipo {t.upper()} generada por el mock.",
            confidence=0.80,
            page_number=1,
        )
        for t in entity_types
    ]


async def extract_entities(
    filename: str,
    entity_types: list[str],
    ocr_engine: str = "auto",
) -> PdfJobResponse:
    await asyncio.sleep(1.2)
    entities = _filter_entities(entity_types)
    return PdfJobResponse(
        job_id=str(uuid.uuid4()),
        filename=filename,
        status="done",
        ocr_engine=ocr_engine,
        entities=entities,
        page_count=12,
        processed_at=datetime.now(timezone.utc),
    )


async def get_job(job_id: str) -> PdfJobResponse:
    await asyncio.sleep(0.1)
    return PdfJobResponse(
        job_id=job_id,
        filename="granada_turismo.pdf",
        status="done",
        ocr_engine="auto",
        entities=_GRANADA_ENTITIES,
        page_count=12,
        processed_at=datetime.now(timezone.utc),
    )
