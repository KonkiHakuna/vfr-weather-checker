import logging
import httpx

from datetime import datetime, timezone
from math import isfinite

from app.services.aviation_weather_parser import (
    parse_visibility,
    parse_ceiling
)

BASE_URL = "https://aviationweather.gov/api/data"

HEADERS = {
    "User-Agent": "VFR-Weather-Checker"
}

logger = logging.getLogger(__name__)


def timestamp_to_iso(timestamp: int):
    # Convert a Unix timestamp to UTC.
    return datetime.fromtimestamp(
        timestamp,
        timezone.utc
    ).isoformat()


def get_report(report_type: str, icao: str):
    # Request a METAR or TAF report.
    try:
        response = httpx.get(
            f"{BASE_URL}/{report_type}",
            params={
                "ids": icao,
                "format": "json"
            },
            headers=HEADERS,
            timeout=15.0
        )

        response.raise_for_status()

        if response.status_code == 204:
            return None

        data = response.json()

        # Validate the response structure.
        if not isinstance(data, list) or not data:
            return None

        for report in data:
            if (
                isinstance(report, dict)
                and report.get("icaoId") == icao
            ):
                return report

        return None

    except (httpx.HTTPError, ValueError) as error:
        logger.warning(
            "%s unavailable for %s: %s",
            report_type.upper(),
            icao,
            error
        )

        return None


def get_numeric_value(value):
    # Reject missing or invalid numeric values.
    if type(value) not in (int, float):
        return None

    if not isfinite(value):
        return None

    return value


def get_metar(icao: str):
    metar = get_report("metar", icao)

    if metar is None:
        return None

    return {
        "icao": metar.get("icaoId"),
        "report_time": metar.get("reportTime"),
        "temperature_c": metar.get("temp"),
        "dew_point_c": metar.get("dewp"),
        "wind_direction_deg": metar.get("wdir"),
        "wind_speed_kt": metar.get("wspd"),
        "visibility": metar.get("visib"),
        "pressure_hpa": metar.get("altim"),
        "flight_category": metar.get("fltCat"),
        "cloud_cover": metar.get("cover"),
        "clouds": metar.get("clouds"),
        "raw_metar": metar.get("rawOb"),
        **parse_visibility(metar.get("visib")),
        **parse_ceiling(metar.get("clouds"))
    }


def get_taf(icao: str):
    taf = get_report("taf", icao)

    if taf is None:
        return None

    forecasts = []

    try:
        valid_from = taf["validTimeFrom"]
        valid_to = taf["validTimeTo"]

        if valid_from >= valid_to:
            raise ValueError("Invalid TAF validity period")

        forecast_data = taf.get("fcsts")

        if not isinstance(forecast_data, list):
            raise ValueError("Invalid forecast data")

        if not forecast_data:
            return None

        for forecast in forecast_data:
            time_from = forecast["timeFrom"]
            time_to = forecast["timeTo"]

            if time_from >= time_to:
                raise ValueError("Invalid forecast period")

            clouds = forecast.get("clouds")

            if clouds is None:
                clouds = []

            if not isinstance(clouds, list):
                raise ValueError("Invalid cloud data")

            for cloud in clouds:
                if not isinstance(cloud, dict):
                    raise ValueError("Invalid cloud layer")

                base = cloud.get("base")

                if base is not None:
                    if get_numeric_value(base) is None:
                        raise ValueError("Invalid cloud base")

            forecasts.append({
                "from": timestamp_to_iso(time_from),
                "to": timestamp_to_iso(time_to),
                "change": forecast.get("fcstChange"),
                "wind_direction_deg": forecast.get("wdir"),
                "wind_speed_kt": get_numeric_value(
                    forecast.get("wspd")
                ),
                "wind_gust_kt": get_numeric_value(
                    forecast.get("wgst")
                ),
                "visibility": forecast.get("visib"),
                "weather": forecast.get("wxString"),
                "clouds": clouds,
                "probability": forecast.get("probability"),

                "change_complete_time": (
                    timestamp_to_iso(forecast["timeBec"])
                    if forecast.get("timeBec") is not None
                    else None
                ),

                "vertical_visibility": forecast.get("vertVis"),

                **parse_visibility(forecast.get("visib")),
                **parse_ceiling(clouds)
            })

        return {
            "icao": taf.get("icaoId"),
            "issue_time": taf.get("issueTime"),
            "valid_from": timestamp_to_iso(valid_from),
            "valid_to": timestamp_to_iso(valid_to),
            "raw_taf": taf.get("rawTAF"),
            "forecasts": forecasts,
        }

    except (
        KeyError,
        TypeError,
        ValueError,
        OverflowError,
        OSError,
        AttributeError
    ) as error:
        logger.warning(
            "Invalid TAF data for %s: %s",
            icao,
            error
        )

        return None