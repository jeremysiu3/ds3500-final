import io
import logging
from pathlib import Path
import pandas as pd
from fastapi import FastAPI, File, HTTPException, UploadFile
from src import HealthResponse, setup_logging, ProcessConfig, log_requests, UploadInfo, ProcessingReport, MetaResponse, shared
from data_pipeline import create_cleaning_report, process_data, validate_dataframe
from src.storage import GAME_COLUMNS
from src.routers.regions import router as regions_router
from src.routers import trends
from src.routers.publishers import router as publishers_router
from src.routers.lifecycle import router as lifecycle_router


SALES_COLUMNS = ["na_sales", "eu_sales", "jp_sales", "other_sales", "global_sales"]

setup_logging(verbose=True)
logger = logging.getLogger(__name__)

app = FastAPI(title="Video Game Sales API", version="1.0.0")
app.include_router(regions_router)
app.middleware("http")(log_requests)
app.include_router(trends.router)
app.include_router(publishers_router)
app.include_router(lifecycle_router)

@app.get("/health", response_model=HealthResponse)
def health_check():
    """Return the application status and version."""
    return {"status": "ok", "version": "1.0.0"}

@app.post("/upload", response_model=UploadInfo)
async def upload_games(file: UploadFile = File(...)):
    """Read vgsales.csv, clean it, and replace the stored games."""
    suffix = Path(file.filename).suffix.lower()
    if suffix != ".csv":
        logger.warning(f"Unsupported file format: {suffix}")
        raise HTTPException(status_code=400, detail="Only CSV files are supported.")

    contents = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(contents))
    except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError) as error:
        logger.warning(f"Cannot read CSV: {error}")
        raise HTTPException(status_code=400, detail="Cannot read the uploaded CSV.")

    df.columns = df.columns.str.lower()
    if sorted(df.columns) != sorted(GAME_COLUMNS):
        logger.warning(f"Unexpected columns: {list(df.columns)}")
        raise HTTPException(status_code=400, detail=f"CSV columns must be exactly: {GAME_COLUMNS}")
    if df.empty:
        logger.warning("Uploaded CSV has no data rows")
        raise HTTPException(status_code=400, detail="CSV must contain at least one data row.")

    rows_before = len(df)
    df = validate_dataframe(df[GAME_COLUMNS], GAME_COLUMNS, ["rank", "year"] + SALES_COLUMNS)
    df = df.dropna(subset=["year"])
    df["year"] = df["year"].astype(int)
    df["publisher"] = df["publisher"].fillna("Unknown")
    rows_dropped = rows_before - len(df)

    shared.storage.save(df)
    shared.cache.invalidate()
    logger.info(f"Uploaded games: filename={file.filename}, rows={len(df)}, rows_dropped={rows_dropped}")
    return {"filename": file.filename, "rows": len(df), "rows_dropped": rows_dropped}

@app.get("/meta", response_model=MetaResponse)
def get_meta():
    """Return the dropdown options and year range for the UI."""
    return shared.storage.get_meta()

@app.post("/process", response_model=ProcessingReport)
def process_games(config: ProcessConfig):
    """Validate and process the stored games using MP1 functions."""
    df = shared.storage.get()
    if df.empty:
        logger.warning("No games stored")
        raise HTTPException(status_code=400, detail="No games stored. Upload a CSV first.")

    config_dict = config.model_dump()
    validation = config_dict["validation"]

    try:
        for col in validation["numeric_columns"]:
            if col not in df.columns:
                raise ValueError(f"Missing numeric column: {col}")

        validated = validate_dataframe(df, validation["required_columns"], validation["numeric_columns"])
        validation_removed = len(df) - len(validated)
        validated = validated.copy()
        processed = process_data(validated, config_dict)
    except ValueError as error:
        logger.warning(f"Processing failed: error={error}")
        raise HTTPException(status_code=400, detail=str(error))

    report = create_cleaning_report(validated, processed)
    shared.storage.save(processed)
    shared.cache.invalidate()
    logger.info(f"Processed games: validation_removed={validation_removed}, " f"rows_before={report['rows_before']}, rows_after={report['rows_after']}")
    return {
        "validation_rows_removed": validation_removed,
        "cleaning_report": report
    }
