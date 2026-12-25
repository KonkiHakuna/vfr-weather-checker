
from datetime import datetime

from math import isfinite

from app.services.taf_timeline_service import (
    get_taf_scenarios
)

RISK_LEVELS = {
    "LOW": 0,
    "MODERATE": 1,
    "HIGH": 2,
    "SEVERE": 3,
}


def get_risk_level(factors: dict) -> str:
    # Use the highest known risk level.
    known = [
        level for level in factors.values()
        if level in RISK_LEVELS
    ]

    if not known:
        return "UNKNOWN"

    return max(known, key=lambda level: RISK_LEVELS[level])

def get_data_status(factors: dict) -> str:
    # Check whether all evaluated factors are available.
    if not factors:
        return "INCOMPLETE"

    if any(level not in RISK_LEVELS for level in factors.values()):
        return "INCOMPLETE"

    return "COMPLETE"

def get_detected_category(
    visibility_m=None,
    ceiling_ft=None,
    no_ceiling=False
):
    visibility_sm = (
        visibility_m / 1609.344
        if visibility_m is not None
        else None
    )

    if (
        (visibility_sm is not None and visibility_sm < 1)
        or (ceiling_ft is not None and ceiling_ft < 500)
    ):
        return "LIFR"

    if (
        (visibility_sm is not None and visibility_sm < 3)
        or (ceiling_ft is not None and ceiling_ft < 1000)
    ):
        return "IFR"

    if (
        (visibility_sm is not None and visibility_sm <= 5)
        or (ceiling_ft is not None and ceiling_ft <= 3000)
    ):
        return "MVFR"

    if visibility_sm is None:
        return "UNKNOWN"

    if ceiling_ft is None and not no_ceiling:
        return "UNKNOWN"

    return "VFR"

def get_flight_category(
    visibility_m=None,
    ceiling_ft=None,
    ceiling_status=None
):
    # A complete category requires both weather elements.
    if visibility_m is None:
        return "UNKNOWN"

    if ceiling_status == "UNKNOWN":
        return "UNKNOWN"

    no_ceiling = (
        ceiling_status == "NO_REPORTED_CEILING"
    )

    if ceiling_ft is None and not no_ceiling:
        return "UNKNOWN"

    return get_detected_category(
        visibility_m,
        ceiling_ft,
        no_ceiling
    )

def evaluate_weather(weather: dict | None):
    if weather is None:
        return {
            "rating": "UNKNOWN",
            "risk_level": "UNKNOWN",
            "flight_category": "UNKNOWN",
            "factors": {},
            "issues": ["Weather data unavailable"],
            "data_status": "INCOMPLETE",
        }

    factors = {}
    issues = []

    visibility = weather.get("visibility_m")
    wind = weather.get("wind_speed_kt")
    gusts = weather.get("wind_gusts_kt")
    precipitation = weather.get("precipitation_mm")

    # Read wind data at the selected cruise altitude.
    cruise_wind = weather.get("cruise_wind") or {}
    cruise_wind_speed = cruise_wind.get("wind_speed_kt")

    # Evaluate visibility.
    if visibility is None:
        factors["visibility"] = "UNKNOWN"
        issues.append("Visibility data unavailable")
    elif visibility < 1609:
        factors["visibility"] = "SEVERE"
        issues.append("Very low visibility")
    elif visibility < 5000:
        factors["visibility"] = "HIGH"
        issues.append("Low visibility")
    elif visibility < 8000:
        factors["visibility"] = "MODERATE"
        issues.append("Reduced visibility")
    else:
        factors["visibility"] = "LOW"

    # Evaluate wind speed.
    if wind is None:
        factors["wind"] = "UNKNOWN"
        issues.append("Wind data unavailable")
    elif wind > 30:
        factors["wind"] = "SEVERE"
        issues.append("Very strong wind")
    elif wind > 20:
        factors["wind"] = "HIGH"
        issues.append("Strong wind")
    elif wind > 12:
        factors["wind"] = "MODERATE"
        issues.append("Moderate wind")
    else:
        factors["wind"] = "LOW"

    # Evaluate wind speed at cruise altitude.
    if cruise_wind_speed is None:
        factors["cruise_wind"] = "UNKNOWN"
        issues.append("Cruise wind data unavailable")
    elif cruise_wind_speed > 40:
        factors["cruise_wind"] = "SEVERE"
        issues.append("Very strong cruise wind")
    elif cruise_wind_speed > 30:
        factors["cruise_wind"] = "HIGH"
        issues.append("Strong cruise wind")
    elif cruise_wind_speed > 20:
        factors["cruise_wind"] = "MODERATE"
        issues.append("Moderate cruise wind")
    else:
        factors["cruise_wind"] = "LOW"

    # Evaluate wind gusts.
    if gusts is None:
        factors["wind_gusts"] = "UNKNOWN"
        issues.append("Wind gust data unavailable")
    elif gusts > 40:
        factors["wind_gusts"] = "SEVERE"
        issues.append("Very strong wind gusts")
    elif gusts > 25:
        factors["wind_gusts"] = "HIGH"
        issues.append("Strong wind gusts")
    elif gusts > 18:
        factors["wind_gusts"] = "MODERATE"
        issues.append("Moderate wind gusts")
    else:
        factors["wind_gusts"] = "LOW"

    # Evaluate precipitation amount.
    if precipitation is None:
        factors["precipitation"] = "UNKNOWN"
        issues.append("Precipitation data unavailable")
    elif precipitation >= 7.5:
        factors["precipitation"] = "SEVERE"
        issues.append("Very heavy precipitation")
    elif precipitation >= 2.5:
        factors["precipitation"] = "HIGH"
        issues.append("Heavy precipitation")
    elif precipitation > 0:
        factors["precipitation"] = "MODERATE"
        issues.append("Precipitation expected")
    else:
        factors["precipitation"] = "LOW"

    risk_level = get_risk_level(factors)

    # Cloud ceiling is not currently provided by route forecasts.
    factors["cloud_ceiling"] = "UNKNOWN"
    issues.append("Cloud ceiling data unavailable")

    risk_level = get_risk_level(factors)

    return {
        "rating": risk_level,
        "risk_level": risk_level,
        "data_status": get_data_status(factors),
        "flight_category": get_flight_category(
            visibility_m=visibility
        ),
        "factors": factors,
        "issues": issues,
        "detected_category": get_detected_category(
            visibility_m=visibility
        )
    }

def get_wind_risk(speed, moderate, high, severe):
    if (
        type(speed) not in (int, float)
        or not isfinite(speed)
        or speed < 0
    ):
        return "UNKNOWN"

    if speed > severe:
        return "SEVERE"

    if speed > high:
        return "HIGH"

    if speed > moderate:
        return "MODERATE"

    return "LOW"

def evaluate_taf_conditions(conditions: dict):
    factors = {}
    issues = []

    visibility = conditions.get("visibility_m")
    ceiling = conditions.get("ceiling_ft")
    ceiling_status = conditions.get("ceiling_status")

    visibility_qualifier = conditions.get(
        "visibility_qualifier"
    )

    # Do not treat a lower bound as an exact measurement.
    if visibility_qualifier == "AT_LEAST":
        if visibility is None or visibility <= 5 * 1609.344:
            visibility = None

    category = get_flight_category(
        visibility,
        ceiling,
        ceiling_status
    )

    detected_category = get_detected_category(
        visibility,
        ceiling,
        no_ceiling=(
            ceiling_status == "NO_REPORTED_CEILING"
        )
    )

    category_risks = {
        "VFR": "LOW",
        "MVFR": "MODERATE",
        "IFR": "HIGH",
        "LIFR": "SEVERE",
        "UNKNOWN": "UNKNOWN"
    }

    factors["flight_conditions"] = category_risks[
        detected_category
    ]

    # Evaluate sustained wind and reported gusts.
    factors["wind"] = get_wind_risk(
        conditions.get("wind_speed_kt"),
        12, 20, 30
    )

    factors["wind_gusts"] = get_wind_risk(
        conditions.get("wind_gust_kt"),
        18, 25, 40
    )

    # Detect convective clouds.
    for cloud in conditions.get("clouds") or []:
        if cloud.get("type") in ("CB", "TCU"):
            factors["convection"] = "SEVERE"

    # Report detected weather issues.
    for name, level in factors.items():
        if level != "LOW":
            label = name.replace("_", " ").capitalize()
            issues.append(f"{label}: {level}")

    if category == "UNKNOWN":
        issues.append(
            "Flight category cannot be fully determined"
        )

    risk_level = get_risk_level(factors)
    data_status = get_data_status(factors)

    if category == "UNKNOWN":
        data_status = "INCOMPLETE"

    return {
        "risk_level": risk_level,
        "data_status": data_status,
        "flight_category": category,
        "detected_category": detected_category,
        "factors": factors,
        "issues": issues
    }

def evaluate_taf(
    taf: dict | None,
    flight_time: datetime
):
    scenarios = get_taf_scenarios(
        taf,
        flight_time
    )

    if scenarios["status"] == "UNAVAILABLE":
        return {
            "rating": "UNKNOWN",
            "risk_level": "UNKNOWN",
            "data_status": "INCOMPLETE",
            "flight_category": "UNKNOWN",
            "prevailing_category": "UNKNOWN",
            "worst_case_category": "UNKNOWN",
            "timeline_status": "UNAVAILABLE",
            "factors": {},
            "issues": [scenarios["reason"]],
        }

    # Evaluate prevailing weather.
    prevailing = {
        "conditions": scenarios["prevailing"],
        "evaluation": evaluate_taf_conditions(
            scenarios["prevailing"]
        )
    }

    # Evaluate BECMG target conditions.
    transitions = []

    for scenario in scenarios["transitions"]:
        transitions.append({
            **scenario,
            "evaluation": evaluate_taf_conditions(
                scenario["conditions"]
            )
        })

    # Evaluate TEMPO and PROB scenarios.
    alternatives = []

    for scenario in scenarios["alternatives"]:
        alternatives.append({
            **scenario,
            "evaluation": evaluate_taf_conditions(
                scenario["conditions"]
            )
        })

    all_scenarios = [
        prevailing,
        *transitions,
        *alternatives
    ]

    evaluations = [
        scenario["evaluation"]
        for scenario in all_scenarios
    ]

    # Combine the highest detected risks.
    combined_factors = {}

    for evaluation in evaluations:
        for name, level in evaluation["factors"].items():
            previous = combined_factors.get(
                name,
                "UNKNOWN"
            )

            if level in RISK_LEVELS and (
                previous not in RISK_LEVELS
                or RISK_LEVELS[level] > RISK_LEVELS[previous]
            ):
                combined_factors[name] = level

            elif name not in combined_factors:
                combined_factors[name] = level

    # Find the worst classified forecast scenario.
    category_order = {
        "UNKNOWN": -1,
        "VFR": 0,
        "MVFR": 1,
        "IFR": 2,
        "LIFR": 3
    }

    worst_category = max(
        (
            item["flight_category"]
            for item in evaluations
        ),
        key=lambda category: category_order[category]
    )

    prevailing_category = prevailing[
        "evaluation"
    ]["flight_category"]

    # Do not present transitional conditions as certain.
    flight_category = (
        "UNKNOWN"
        if scenarios["status"] == "TRANSITION"
        else prevailing_category
    )

    data_status = (
        "COMPLETE"
        if all(
            item["data_status"] == "COMPLETE"
            for item in evaluations
        )
        else "INCOMPLETE"
    )

    # Preserve the source of each detected issue.
    issues = []

    for scenario in all_scenarios:
        source = scenario.get("change", "PREVAILING")
        probability = scenario.get("probability")

        if probability is not None:
            source = f"{source}{probability}"

        for issue in scenario["evaluation"]["issues"]:
            issues.append(
                f"{taf['icao']} [{source}]: {issue}"
            )

    risk_level = get_risk_level(combined_factors)

    return {
        "rating": risk_level,
        "risk_level": risk_level,
        "data_status": data_status,
        "flight_category": flight_category,
        "prevailing_category": prevailing_category,
        "worst_case_category": worst_category,
        "timeline_status": scenarios["status"],
        "prevailing": prevailing,
        "transitions": transitions,
        "alternatives": alternatives,
        "factors": combined_factors,
        "issues": list(dict.fromkeys(issues))
    }

def evaluate_flight(
    route_points: list,
    departure_evaluation: dict,
    arrival_evaluation: dict
):
    # Collect airport and route evaluations.
    route_evaluations = [
        point["evaluation"]
        for point in route_points
    ]

    evaluations = [
        departure_evaluation,
        arrival_evaluation,
        *route_evaluations
    ]

    # Collect unique issues.
    issues = list(dict.fromkeys(
        issue
        for evaluation in evaluations
        for issue in evaluation.get("issues", [])
    ))

    # Count route points by risk level.
    risk_counts = {
        "LOW": 0,
        "MODERATE": 0,
        "HIGH": 0,
        "SEVERE": 0,
        "UNKNOWN": 0
    }

    for evaluation in route_evaluations:
        level = evaluation.get("risk_level", "UNKNOWN")
        risk_counts[level if level in risk_counts else "UNKNOWN"] += 1

    # Find the highest known risk across airports and route.
    known_levels = [
        evaluation.get("risk_level")
        for evaluation in evaluations
        if evaluation.get("risk_level") in RISK_LEVELS
    ]

    risk_level = (
        max(known_levels, key=lambda level: RISK_LEVELS[level])
        if known_levels
        else "UNKNOWN"
    )

    # Count unavailable route weather data.
    missing_weather_data = sum(
        not point.get("weather", {}).get("open_meteo")
        for point in route_points
    )

    # Count route points without a confirmed flight category.
    unknown_flight_categories = sum(
        evaluation.get("flight_category") == "UNKNOWN"
        for evaluation in route_evaluations
    )

    # Count unavailable airport assessments.
    unknown_airport_evaluations = sum(
        evaluation.get("risk_level") == "UNKNOWN"
        for evaluation in (
            departure_evaluation,
            arrival_evaluation
        )
    )

    # Check the completeness of airport and route evaluations.
    data_status = (
        "COMPLETE"
        if route_points and all(
            evaluation.get("data_status") == "COMPLETE"
            for evaluation in evaluations
        )
        else "INCOMPLETE"
    )

    return {
        "rating": risk_level,
        "risk_level": risk_level,
        "issues": issues,
        "risk_counts": risk_counts,
        "missing_weather_data": missing_weather_data,
        "unknown_flight_categories": unknown_flight_categories,
        "unknown_airport_evaluations": unknown_airport_evaluations,
        "evaluated_points": len(route_points),
        "data_status": data_status
    }
