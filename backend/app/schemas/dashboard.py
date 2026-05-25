from typing import Literal, Optional, Union

from pydantic import BaseModel, Field

ColumnType = Literal["numeric", "categorical", "date"]
Separator = Literal[",", ";", "\t", "|", "auto"]
Encoding = Literal["utf-8", "latin-1", "windows-1252", "iso-8859-15", "auto"]
QuoteChar = Literal['"', "'", "none"]
FilterOp = Literal["equals", "not_equals", "gt", "lt", "gte", "lte", "between", "contains"]
Aggregation = Literal["sum", "avg", "count", "min", "max", "none"]
ChartType = Literal["bar", "line", "pie", "scatter", "area"]


class CsvParseOptions(BaseModel):
    separator: Separator = "auto"
    encoding: Encoding = "auto"
    quote_char: QuoteChar = '"'


class CsvColumnSchema(BaseModel):
    name: str
    type: ColumnType
    sample_values: list[str]


class CsvDatasetResponse(BaseModel):
    dataset_id: str
    filename: str
    row_count: int
    columns: list[CsvColumnSchema]
    preview_rows: list[dict] = Field(default_factory=list)
    detected_separator: Optional[str] = None
    detected_encoding: Optional[str] = None


class ChartFilter(BaseModel):
    column: str
    operator: FilterOp
    value: Union[str, float, int, list]


class ChartSpec(BaseModel):
    type: ChartType
    x_axis: str
    y_axis: str
    group_by: Optional[str] = None
    aggregation: Aggregation = "sum"
    filters: list[ChartFilter] = Field(default_factory=list)
    title: str = ""


class ChartDataResponse(BaseModel):
    spec: ChartSpec
    labels: list[str]
    datasets: list[dict]
    rows_after_filter: int


class GenerateChartRequest(BaseModel):
    dataset_id: str
    prompt: str


class ChartDataRequest(BaseModel):
    dataset_id: str
    spec: ChartSpec
