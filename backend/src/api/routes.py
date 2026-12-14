import hashlib
import logging
import pickle
import re
import time
from pathlib import Path

import orjson
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from src.api.lever_keys import LEVER_DEFAULTS, LEVER_KEYS, parse_lever_string
from src.config.settings import settings
from src.utils.cache_decorator import BytesCoder, conditional_cache
from src.utils.job_limiter import JobLimiter, TooManyJobs
from src.utils.json_body import dump_json, gzip_json, gzip_json_response
from src.utils.model_package import (
    DATAMATRIX_DIR,
    filter_country_and_load_data_from_pickles,
    get_lever_data_to_plot,
    runner,
)
from src.utils.profile_config import get_active_profile, profile_value
from src.utils.region_config import RegionConfig
from src.utils.sector_config import SectorConfig
from src.utils.serialize_model import serialize_model_output
from src.utils.transform_model import (
    transform_datamatrix_to_clean_structure,
    transform_lever_data_for_echarts,
)

router = APIRouter()
logger = logging.getLogger("uvicorn")


@router.get("/health")
async def health_check() -> dict:
    """Check if the API and its dependencies are healthy"""
    return {
        "status": "healthy",
    }


years_setting = [
    1990,
    2025,
    2030,
    2050,
    5,
]  # [start_year, current_year, future_year, end_year, step]
country_list = [RegionConfig.get_current_region()]

# Get all possible sectors for data loading (use the most complete sector's dependencies)
all_sectors = SectorConfig.get_all_available_sectors()

# Some modules need every country, not only the region: they model imports, so
# they need the trade partners too. The profile lists them.
UNFILTERED_SECTORS = profile_value("UNFILTERED_SECTORS", [])


def load_model_input(countries: list[str], sectors: list[str]) -> dict:
    """Read the pickles of these sectors, keeping only the countries asked for.

    The sectors in UNFILTERED_SECTORS keep all their countries.
    """
    filtered = [s for s in sectors if s not in UNFILTERED_SECTORS]
    unfiltered = [s for s in sectors if s in UNFILTERED_SECTORS]

    data = {}
    if filtered:
        data.update(
            filter_country_and_load_data_from_pickles(
                country_list=countries, modules_list=filtered
            )
        )
    if unfiltered:
        data.update(
            filter_country_and_load_data_from_pickles(
                country_list=countries, modules_list=unfiltered, filter_country=False
            )
        )
    return data


# from database/data/datamatrix/.* reads the pickles, filters the countries, and loads them
DM_input = load_model_input(country_list, all_sectors)


@router.get("/v1/app-config")
async def app_config() -> dict:
    """Everything the frontend needs to know about this deployment."""
    return {
        "status": "success",
        "profile": get_active_profile(),
        "title": profile_value("TITLE"),
        "logo": profile_value("LOGO"),
        "current_region": RegionConfig.get_current_region(),
        "available_regions": RegionConfig.get_available_regions(),
        "sectors": profile_value("SECTORS", []),
        "lever_keys": LEVER_KEYS,
        "lever_defaults": LEVER_DEFAULTS,
    }


# The model is slow and the site is public, so every model run and every pickle
# read goes through here
jobs = JobLimiter(settings.MODEL_MAX_RUNNING, settings.MODEL_MAX_WAITING)

# Names the datamatrix endpoint can read
DATAMATRIX_NAMES = {
    "agriculture",
    "ammonia",
    "buildings",
    "climate",
    "district-heating",
    "emissions",
    "industry",
    "landuse",
    "lifestyles",
    "minerals_new",
    "minerals",
    "oil-refinery",
    "transport",
}


def _error(status_code: int, message: str) -> JSONResponse:
    return JSONResponse({"status": "error", "message": message}, status_code)


def _busy() -> JSONResponse:
    response = _error(503, "The server is busy, try again in a few seconds")
    response.headers["Retry-After"] = "5"
    return response


def _is_unknown_sector(sector: str | None) -> bool:
    # Normal for some pages: the frontend shows the tabs of every profile, but
    # the model only has the sectors of its own. These pages are just empty.
    return bool(sector) and sector not in SectorConfig.get_available_sector_names()


def _sectors_to_run(sector: str | None) -> list[str]:
    """The sectors this one needs, or all of them when there is no sector."""
    if sector:
        return SectorConfig.get_sectors_for(sector)
    return SectorConfig.get_all_available_sectors()


def _run_model(levers: str, sector: str | None) -> bytes:
    lever_setting = parse_lever_string(levers)
    sectors_to_run = _sectors_to_run(sector)
    logger.info(f"Running the model for '{sector or 'all'}': {sectors_to_run}")

    start = time.perf_counter()
    output, KPI = runner(lever_setting, years_setting, DM_input, sectors_to_run, logger)
    run_end = time.perf_counter()

    cleaned_output = transform_datamatrix_to_clean_structure(output)
    sectors = list(cleaned_output)
    data = dump_json(cleaned_output)
    # A TCAF output takes more than 100 MB, free it before the next step
    del output, cleaned_output
    body = gzip_json(
        {
            "fingerprint_result": hashlib.md5(data).hexdigest()[:12],
            "fingerprint_input": hashlib.md5(orjson.dumps(lever_setting)).hexdigest()[
                :12
            ],
            "status": "success",
            "sectors": sectors,
            "kpis": KPI,
            "data": orjson.Fragment(data),
        }
    )
    logger.info(
        f"Model run: {(run_end - start) * 1000:.0f}ms, "
        f"output: {(time.perf_counter() - run_end) * 1000:.0f}ms"
    )
    return body


@conditional_cache(expire=600, coder=BytesCoder)
async def _cached_model_run(levers: str, sector: str | None) -> bytes:
    return await jobs.run(_run_model, levers, sector)


@router.get("/v1/run-model-clean-structure")
async def run_model_clean_structure(
    request: Request, levers: str | None = None, sector: str | None = None
):
    try:
        lever_setting = parse_lever_string(levers)
    except ValueError as exc:
        return _error(400, str(exc))
    if _is_unknown_sector(sector):
        return JSONResponse(
            {"status": "success", "sectors": [], "kpis": {}, "data": {}}
        )

    try:
        # Write the levers again, so the same setting has only one cache entry
        body = await _cached_model_run(
            "".join(str(level) for level in lever_setting.values()), sector or None
        )
    except TooManyJobs:
        return _busy()
    except Exception:
        logger.exception("Model execution failed")
        return _error(500, "Failed to run the model")
    return gzip_json_response(request, body)


@router.get("/v1/version")
async def get_version():
    """Return the current API version from the CHANGELOG.md file."""
    changelog_path = Path(__file__).parent.parent.parent.parent / "CHANGELOG.md"
    version = "Unknown"
    if changelog_path.exists():
        with open(changelog_path, "r") as f:
            for line in f:
                match = re.match(r"## \[([0-9]+\.[0-9]+\.[0-9]+)\]", line)
                if match:
                    version = match.group(1)
                    break
    return {"version": version}


def _read_datamatrix(name: str) -> bytes:
    with open(DATAMATRIX_DIR / f"{name}.pickle", "rb") as f:
        data = pickle.load(f)
    return gzip_json({"status": "success", "data": serialize_model_output(data)})


@conditional_cache(expire=600, coder=BytesCoder)
async def _cached_datamatrix(name: str) -> bytes:
    return await jobs.run(_read_datamatrix, name)


@router.get("/v1/datamatrix/{name}")
async def get_datamatrix(request: Request, name: str):
    """Return the content of a single datamatrix pickle file as a JSON-serializable object."""
    if name not in DATAMATRIX_NAMES:
        return _error(404, "Unknown datamatrix")

    try:
        body = await _cached_datamatrix(name)
    except TooManyJobs:
        return _busy()
    except Exception:
        logger.exception(f"Could not read the datamatrix {name}")
        return _error(500, "Failed to read the datamatrix")
    return gzip_json_response(request, body)


def _read_lever_data(lever_name: str, sector: str | None, country: str) -> bytes:
    modules_list = _sectors_to_run(sector)
    logger.info(
        f"Getting lever data for {lever_name}, sector: {sector or 'all'}, "
        f"country: {country}"
    )
    DM_lever = get_lever_data_to_plot(
        lever_name=lever_name, DM_input=load_model_input([country], modules_list)
    )
    return gzip_json(
        {
            "status": "success",
            "lever_name": lever_name,
            "country": country,
            "sector": sector,
            "modules": modules_list,
            "data": serialize_model_output(transform_lever_data_for_echarts(DM_lever)),
        }
    )


@conditional_cache(expire=600, coder=BytesCoder)
async def _cached_lever_data(
    lever_name: str, sector: str | None, country: str
) -> bytes:
    return await jobs.run(_read_lever_data, lever_name, sector, country)


def _lever_unavailable(lever_name: str) -> JSONResponse:
    # A lever the loaded model has no plottable data for is normal: the lever
    # list comes from the model and not every lever is charted yet. Say so with
    # a 200, a chart that cannot be drawn is not a server error.
    return JSONResponse(
        {
            "status": "unavailable",
            "lever_name": lever_name,
            "message": "No data to plot for this lever",
        }
    )


@router.get("/v1/lever-data/{lever_name}")
async def get_lever_data(
    request: Request,
    lever_name: str,
    sector: str | None = None,
    country: str | None = None,
):
    """Get lever data for plotting and visualization."""
    current_region = RegionConfig.get_current_region()
    country = country or current_region
    if country not in [current_region, *RegionConfig.get_available_regions()]:
        return _error(400, "Unknown country")
    if _is_unknown_sector(sector) or lever_name not in LEVER_KEYS:
        return _lever_unavailable(lever_name)

    try:
        body = await _cached_lever_data(lever_name, sector or None, country)
    except TooManyJobs:
        return _busy()
    except Exception as e:
        logger.warning(f"No lever data for {lever_name}: {e}")
        return _lever_unavailable(lever_name)
    return gzip_json_response(request, body)
