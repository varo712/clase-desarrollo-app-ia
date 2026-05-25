import asyncio
import json
import uuid

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.core.config import settings
from app.schemas.dashboard import (
    ChartDataRequest,
    ChartDataResponse,
    CsvDatasetResponse,
    CsvParseOptions,
    GenerateChartRequest,
)

router = APIRouter()


@router.post("/parse", response_model=CsvDatasetResponse)
async def parse_csv(
    file: UploadFile = File(...),
    separator: str = Form(default="auto"),
    encoding: str = Form(default="auto"),
    quote_char: str = Form(default='"'),
) -> CsvDatasetResponse:
    if not file.filename or not file.filename.lower().endswith((".csv", ".tsv")):
        raise HTTPException(status_code=422, detail="Only CSV and TSV files are accepted")

    if settings.USE_MOCKS:
        from app.services.mock_dashboard_service import parse_csv as mock_parse

        return await mock_parse(file.filename, separator, encoding, quote_char)

    from app.services import dashboard_service

    try:
        opts = CsvParseOptions(
            separator=separator,  # type: ignore[arg-type]
            encoding=encoding,  # type: ignore[arg-type]
            quote_char=quote_char,  # type: ignore[arg-type]
        )
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    content = await file.read()

    try:
        df, enc_used, sep_used = await asyncio.to_thread(
            dashboard_service.parse_csv_bytes, content, opts
        )
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"CSV parsing error: {exc}") from exc

    columns = await asyncio.to_thread(dashboard_service.infer_columns, df)
    preview_rows = json.loads(df.head(50).to_json(orient="records"))

    response = CsvDatasetResponse(
        dataset_id=str(uuid.uuid4()),
        filename=file.filename,
        row_count=len(df),
        columns=columns,
        preview_rows=preview_rows,
        detected_separator=sep_used,
        detected_encoding=enc_used,
    )
    await asyncio.to_thread(dashboard_service.store_dataset, df, response)
    return response


@router.get("/datasets/{dataset_id}", response_model=CsvDatasetResponse)
async def get_dataset(dataset_id: str) -> CsvDatasetResponse:
    if settings.USE_MOCKS:
        from app.services.mock_dashboard_service import get_dataset_response

        result = await get_dataset_response(dataset_id)
        if result is None:
            raise HTTPException(status_code=404, detail="Dataset not found")
        return result

    from app.services import dashboard_service

    result = dashboard_service.get_dataset_response(dataset_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return result


@router.post("/generate-chart", response_model=ChartDataResponse)
async def generate_chart(req: GenerateChartRequest) -> ChartDataResponse:
    if settings.USE_MOCKS:
        from app.services.mock_dashboard_service import generate_chart as mock_gen

        result = await mock_gen(req.dataset_id, req.prompt)
        if result is None:
            raise HTTPException(status_code=404, detail="Dataset not found")
        return result

    from app.services import dashboard_service

    df = dashboard_service.get_dataset(req.dataset_id)
    if df is None:
        raise HTTPException(status_code=404, detail="Dataset not found")

    dataset_response = dashboard_service.get_dataset_response(req.dataset_id)
    filename = dataset_response.filename if dataset_response else "dataset"

    try:
        spec = await asyncio.to_thread(
            dashboard_service.generate_chart_spec_with_llm, df, req.prompt, filename
        )
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Chart spec generation failed: {exc}") from exc

    try:
        chart_data = await asyncio.to_thread(dashboard_service.apply_chart_spec, df, spec)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return chart_data


@router.post("/chart-data", response_model=ChartDataResponse)
async def chart_data(req: ChartDataRequest) -> ChartDataResponse:
    if settings.USE_MOCKS:
        from app.services.mock_dashboard_service import chart_data as mock_data

        result = await mock_data(req.dataset_id, req.spec)
        if result is None:
            raise HTTPException(status_code=404, detail="Dataset not found")
        return result

    from app.services import dashboard_service

    df = dashboard_service.get_dataset(req.dataset_id)
    if df is None:
        raise HTTPException(status_code=404, detail="Dataset not found")

    try:
        result = await asyncio.to_thread(dashboard_service.apply_chart_spec, df, req.spec)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return result
