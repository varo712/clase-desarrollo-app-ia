import asyncio
import uuid

from app.schemas.dashboard import (
    ChartDataResponse,
    ChartSpec,
    CsvColumnSchema,
    CsvDatasetResponse,
)

_MOCK_COLUMNS = [
    CsvColumnSchema(
        name="ciudad",
        type="categorical",
        sample_values=["Madrid", "Barcelona", "Sevilla", "Valencia", "Granada"],
    ),
    CsvColumnSchema(
        name="mes",
        type="categorical",
        sample_values=["enero", "febrero", "marzo", "abril", "mayo"],
    ),
    CsvColumnSchema(
        name="visitantes",
        type="numeric",
        sample_values=["125000", "98500", "67300", "145200", "89000"],
    ),
    CsvColumnSchema(
        name="valoracion_media",
        type="numeric",
        sample_values=["4.2", "4.5", "3.9", "4.7", "4.1"],
    ),
    CsvColumnSchema(
        name="tipo_turismo",
        type="categorical",
        sample_values=["cultural", "playa", "rural", "gastronómico", "cultural"],
    ),
]

_MOCK_PREVIEW_ROWS = [
    {
        "ciudad": "Madrid",
        "mes": "enero",
        "visitantes": 125000,
        "valoracion_media": 4.2,
        "tipo_turismo": "cultural",
    },
    {
        "ciudad": "Barcelona",
        "mes": "febrero",
        "visitantes": 98500,
        "valoracion_media": 4.5,
        "tipo_turismo": "playa",
    },
    {
        "ciudad": "Sevilla",
        "mes": "marzo",
        "visitantes": 67300,
        "valoracion_media": 3.9,
        "tipo_turismo": "cultural",
    },
    {
        "ciudad": "Valencia",
        "mes": "abril",
        "visitantes": 145200,
        "valoracion_media": 4.7,
        "tipo_turismo": "playa",
    },
    {
        "ciudad": "Granada",
        "mes": "mayo",
        "visitantes": 89000,
        "valoracion_media": 4.1,
        "tipo_turismo": "rural",
    },
]

_MOCK_LABELS = ["Madrid", "Barcelona", "Sevilla", "Valencia", "Granada"]
_MOCK_DATA = [125000.0, 98500.0, 67300.0, 145200.0, 89000.0]

_DATASETS: dict[str, CsvDatasetResponse] = {}


async def parse_csv(
    filename: str,
    separator: str = "auto",
    encoding: str = "auto",
    quote_char: str = '"',
) -> CsvDatasetResponse:
    await asyncio.sleep(0.3)

    dataset = CsvDatasetResponse(
        dataset_id=str(uuid.uuid4()),
        filename=filename,
        row_count=120,
        columns=_MOCK_COLUMNS,
        preview_rows=_MOCK_PREVIEW_ROWS,
        detected_separator="," if separator == "auto" else separator,
        detected_encoding="utf-8" if encoding == "auto" else encoding,
    )
    _DATASETS[dataset.dataset_id] = dataset
    return dataset


async def get_dataset_response(dataset_id: str) -> CsvDatasetResponse | None:
    await asyncio.sleep(0.1)
    return _DATASETS.get(dataset_id)


async def generate_chart(dataset_id: str, prompt: str) -> ChartDataResponse | None:
    if dataset_id not in _DATASETS:
        return None
    await asyncio.sleep(0.5)
    spec = ChartSpec(
        type="bar",
        x_axis="ciudad",
        y_axis="visitantes",
        group_by=None,
        aggregation="sum",
        filters=[],
        title=f"Visitantes por ciudad — {prompt[:40]}",
    )
    return ChartDataResponse(
        spec=spec,
        labels=_MOCK_LABELS,
        datasets=[{"label": "visitantes", "data": _MOCK_DATA}],
        rows_after_filter=120,
    )


async def chart_data(dataset_id: str, spec: ChartSpec) -> ChartDataResponse | None:
    if dataset_id not in _DATASETS:
        return None
    await asyncio.sleep(0.2)
    return ChartDataResponse(
        spec=spec,
        labels=_MOCK_LABELS,
        datasets=[{"label": spec.y_axis, "data": _MOCK_DATA}],
        rows_after_filter=120,
    )
