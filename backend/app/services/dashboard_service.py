"""Dashboard CSV parsing, column inference, and chart generation service (synchronous)."""

from __future__ import annotations

import csv as csv_module
import io
import json
import logging
import re
from datetime import datetime

import chardet
import pandas as pd
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from app.core.config import settings
from app.schemas.dashboard import (
    ChartDataResponse,
    ChartFilter,
    ChartSpec,
    CsvColumnSchema,
    CsvDatasetResponse,
    CsvParseOptions,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# In-memory dataset store with LRU eviction
# ---------------------------------------------------------------------------

_DATASETS: dict[str, tuple[pd.DataFrame, CsvDatasetResponse, datetime]] = {}
_MAX_DATASETS = 20


def store_dataset(df: pd.DataFrame, response: CsvDatasetResponse) -> None:
    if len(_DATASETS) >= _MAX_DATASETS:
        oldest_id = min(_DATASETS, key=lambda k: _DATASETS[k][2])
        del _DATASETS[oldest_id]
    _DATASETS[response.dataset_id] = (df, response, datetime.utcnow())


def get_dataset(dataset_id: str) -> pd.DataFrame | None:
    entry = _DATASETS.get(dataset_id)
    if entry is None:
        return None
    df, response, _ = entry
    _DATASETS[dataset_id] = (df, response, datetime.utcnow())
    return df


def get_dataset_response(dataset_id: str) -> CsvDatasetResponse | None:
    entry = _DATASETS.get(dataset_id)
    if entry is None:
        return None
    df, response, _ = entry
    _DATASETS[dataset_id] = (df, response, datetime.utcnow())
    return response


# ---------------------------------------------------------------------------
# CSV parsing
# ---------------------------------------------------------------------------


def _detect_encoding(content: bytes) -> str:
    result = chardet.detect(content[:65536])
    if result.get("confidence", 0) >= 0.7:
        return result.get("encoding") or "utf-8"
    return "utf-8"


def _detect_separator(text: str) -> str:
    sample = text[:4096]
    try:
        dialect = csv_module.Sniffer().sniff(sample, delimiters=",;\t|")
        return dialect.delimiter
    except csv_module.Error:
        return ","


def parse_csv_bytes(
    content: bytes,
    opts: CsvParseOptions,
) -> tuple[pd.DataFrame, str, str]:
    """Parse CSV bytes. Returns (df, encoding_used, separator_used)."""
    encoding = _detect_encoding(content) if opts.encoding == "auto" else opts.encoding

    text = content.decode(encoding, errors="replace")

    sep = _detect_separator(text) if opts.separator == "auto" else opts.separator

    pandas_kwargs: dict = {"sep": sep, "on_bad_lines": "warn"}

    if opts.quote_char == "none":
        pandas_kwargs["quoting"] = csv_module.QUOTE_NONE
        pandas_kwargs["escapechar"] = "\\"
    else:
        pandas_kwargs["quotechar"] = opts.quote_char

    df = pd.read_csv(io.StringIO(text), **pandas_kwargs)
    return df, encoding, sep


def infer_columns(df: pd.DataFrame) -> list[CsvColumnSchema]:
    columns = []
    for col_name in df.columns:
        series = df[col_name]
        if pd.api.types.is_numeric_dtype(series):
            col_type: str = "numeric"
        else:
            try:
                sample = series.dropna().head(20)
                parsed: pd.Series = pd.to_datetime(sample, errors="coerce")  # type: ignore[assignment]
                null_rate = parsed.isna().sum() / max(len(parsed), 1)  # type: ignore[arg-type]
                col_type = "date" if null_rate < 0.3 else "categorical"
            except Exception:
                col_type = "categorical"

        sample_values = [str(v) for v in series.dropna().unique()[:5]]
        columns.append(
            CsvColumnSchema(name=str(col_name), type=col_type, sample_values=sample_values)  # type: ignore[arg-type]
        )
    return columns


# ---------------------------------------------------------------------------
# Chart spec generation with LLM
# ---------------------------------------------------------------------------

_SYSTEM_PROMPT = """\
Eres un asistente de visualización de datos.
Dado un dataset con columnas tipadas y filas de muestra, y una descripción en lenguaje natural,
devuelve una especificación JSON para configurar la gráfica.

Responde ÚNICAMENTE con un objeto JSON válido (sin texto adicional, sin bloques de código):
{{"type": "bar", "x_axis": "col", "y_axis": "col", "group_by": null,
"aggregation": "sum", "filters": [], "title": "Título"}}

Valores permitidos:
- type: "bar", "line", "pie", "scatter", "area"
- x_axis / y_axis: nombre exacto de columna del dataset
- group_by: nombre de columna para series agrupadas, o null
- aggregation: "sum", "avg", "count", "min", "max", "none"
- filters: lista vacía [] o filtros con estructura:
  {{"column": "col", "operator": "equals", "value": "val"}}
  Operadores: "equals", "not_equals", "gt", "lt", "gte", "lte", "between", "contains"
  Para "between": "value" es una lista con dos números: [min, max]
- title: título descriptivo

Usa solo los nombres de columna exactos proporcionados."""

_HUMAN_TEMPLATE = """\
Dataset: {filename}
Columnas:
{columns_info}

Muestra de datos:
{sample_rows}

Petición: {prompt}

Responde solo con el JSON."""

_FENCE_RE = re.compile(r"^```(?:json)?\s*\n?(.*?)\n?```\s*$", re.DOTALL)


def _parse_llm_json(raw: str) -> ChartSpec:
    text = raw.strip()
    m = _FENCE_RE.match(text)
    if m:
        text = m.group(1).strip()
    data = json.loads(text)
    if isinstance(data, list):
        data = data[0] if data else {}
    return ChartSpec.model_validate(data)


def generate_chart_spec_with_llm(
    df: pd.DataFrame,
    prompt: str,
    filename: str = "dataset",
) -> ChartSpec:
    """Call LLM to generate a ChartSpec from a natural language prompt."""
    llm = ChatOpenAI(
        base_url=settings.LLM_BASE_URL,
        api_key=settings.LLM_API_KEY,
        model=settings.LLM_MODEL_NAME,
        temperature=0.0,
    )
    template = ChatPromptTemplate.from_messages(
        [("system", _SYSTEM_PROMPT), ("human", _HUMAN_TEMPLATE)]
    )
    chain = template | llm

    cols = infer_columns(df)
    columns_info = "\n".join(
        f"- {c.name} ({c.type}): {', '.join(c.sample_values[:3])}" for c in cols
    )
    sample_rows = df.head(5).to_string(index=False)

    response = chain.invoke(
        {
            "filename": filename,
            "columns_info": columns_info,
            "sample_rows": sample_rows,
            "prompt": prompt,
        }
    )
    return _parse_llm_json(response.content)  # type: ignore[union-attr]


# ---------------------------------------------------------------------------
# Chart data computation — NEVER modifies the original DataFrame
# ---------------------------------------------------------------------------

_AGG_MAP: dict[str, str] = {
    "sum": "sum",
    "avg": "mean",
    "count": "count",
    "min": "min",
    "max": "max",
}


def _apply_filter(df: pd.DataFrame, f: ChartFilter) -> pd.DataFrame:
    col = f.column
    val = f.value
    op = f.operator
    series = df[col]

    if op == "contains":
        return df[series.astype(str).str.contains(str(val), case=False, na=False)]  # type: ignore[return-value]

    if op in ("gt", "lt", "gte", "lte", "between"):
        numeric_series = pd.to_numeric(series, errors="coerce")
        if op == "gt":
            return df[numeric_series > float(val)]  # type: ignore[return-value, arg-type]
        if op == "lt":
            return df[numeric_series < float(val)]  # type: ignore[return-value, arg-type]
        if op == "gte":
            return df[numeric_series >= float(val)]  # type: ignore[return-value, arg-type]
        if op == "lte":
            return df[numeric_series <= float(val)]  # type: ignore[return-value, arg-type]
        # between
        vals = val if isinstance(val, list) else [val, val]
        return df[  # type: ignore[return-value]
            (numeric_series >= float(vals[0])) & (numeric_series <= float(vals[1]))
        ]

    # equals / not_equals — try numeric first for numeric columns
    if pd.api.types.is_numeric_dtype(series):
        try:
            nval = float(str(val))
            numeric_series = pd.to_numeric(series, errors="coerce")
            if op == "equals":
                return df[numeric_series == nval]  # type: ignore[return-value]
            return df[numeric_series != nval]  # type: ignore[return-value]
        except ValueError:
            pass

    str_val = str(val)
    if op == "equals":
        return df[series.astype(str) == str_val]  # type: ignore[return-value]
    return df[series.astype(str) != str_val]  # type: ignore[return-value]


def apply_chart_spec(df: pd.DataFrame, spec: ChartSpec) -> ChartDataResponse:
    """Compute chart data from DataFrame and spec. Never modifies the original df."""
    filtered = df.copy()

    all_cols = set(filtered.columns.astype(str))
    for required in [spec.x_axis, spec.y_axis]:
        if required not in all_cols:
            raise ValueError(f"Column '{required}' not found in dataset")
    if spec.group_by and spec.group_by not in all_cols:
        raise ValueError(f"Column '{spec.group_by}' not found in dataset")
    for f in spec.filters:
        if f.column not in all_cols:
            raise ValueError(f"Filter column '{f.column}' not found in dataset")

    for f in spec.filters:
        filtered = _apply_filter(filtered, f)

    rows_after_filter = len(filtered)
    x, y = spec.x_axis, spec.y_axis

    labels: list[str]
    datasets: list[dict]

    if spec.aggregation == "none":
        labels = [str(v) for v in filtered[x].tolist()]
        numeric_y: pd.Series = pd.to_numeric(filtered[y], errors="coerce")  # type: ignore[assignment]
        data = numeric_y.fillna(0).tolist()
        datasets = [{"label": y, "data": data}]

    elif spec.group_by:
        agg_fn = _AGG_MAP.get(spec.aggregation, "sum")
        agg_result = filtered.groupby([x, spec.group_by])[y].agg(agg_fn).reset_index()
        labels = sorted(str(v) for v in agg_result[x].unique().tolist())
        groups = sorted(str(v) for v in agg_result[spec.group_by].unique().tolist())

        datasets = []
        for group in groups:
            group_rows = agg_result[agg_result[spec.group_by].astype(str) == group]
            numeric_grp: pd.Series = pd.to_numeric(group_rows[y], errors="coerce")  # type: ignore[assignment]
            group_dict: dict[str, float] = dict(
                zip(group_rows[x].astype(str).tolist(), numeric_grp.fillna(0).tolist())
            )
            datasets.append({"label": group, "data": [group_dict.get(lbl, 0.0) for lbl in labels]})

    else:
        agg_fn = _AGG_MAP.get(spec.aggregation, "sum")
        agg_series = filtered.groupby(x)[y].agg(agg_fn)
        labels = [str(v) for v in agg_series.index.tolist()]
        numeric_agg: pd.Series = pd.to_numeric(agg_series, errors="coerce")  # type: ignore[assignment]
        data = numeric_agg.fillna(0).tolist()
        datasets = [{"label": y, "data": data}]

    return ChartDataResponse(
        spec=spec,
        labels=labels,
        datasets=datasets,
        rows_after_filter=rows_after_filter,
    )
