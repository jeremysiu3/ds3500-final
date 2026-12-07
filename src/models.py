from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    version: str


class DatasetInfo(BaseModel):
    id: int
    filename: str
    rows: int
    columns: int
    column_names: list[str]


class ValidationSettings(BaseModel):
    required_columns: list[str] = Field(default_factory=list)
    numeric_columns: list[str] = Field(default_factory=list)


class MissingSettings(BaseModel):
    enabled: bool = True
    axis: str = "rows"


class OutlierSettings(BaseModel):
    enabled: bool = False
    columns: list[str] = Field(default_factory=list)
    method: str = "iqr"
    threshold: float = 1.5


class ProcessingSettings(BaseModel):
    remove_duplicates: bool = True
    missing: MissingSettings = Field(default_factory=MissingSettings)
    outliers: OutlierSettings = Field(default_factory=OutlierSettings)


class ProcessConfig(BaseModel):
    validation: ValidationSettings = Field(default_factory=ValidationSettings)
    processing: ProcessingSettings = Field(default_factory=ProcessingSettings)


class ProcessingReport(BaseModel):
    validation_rows_removed: int
    cleaning_report: dict


class UploadInfo(BaseModel):
    filename: str
    rows: int
    rows_dropped: int


class MetaResponse(BaseModel):
    genres: list[str]
    platforms: list[str]
    publishers: list[str]
    min_year: int | None
    max_year: int | None


class TrendPoint(BaseModel):
    year: int
    sales: float
    rolling_avg: float


class TrendsResponse(BaseModel):
    region: str
    window: int
    points: list[TrendPoint]
