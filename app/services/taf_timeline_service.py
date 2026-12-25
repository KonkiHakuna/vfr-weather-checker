from datetime import datetime


WEATHER_FIELDS = (
    "visibility",
    "visibility_m",
    "visibility_qualifier",
    "clouds",
    "ceiling_ft",
    "ceiling_status",
    "vertical_visibility",
    "wind_direction_deg",
    "wind_speed_kt",
    "wind_gust_kt",
    "weather"
)


def get_conditions(forecast: dict):
    # Extract weather parameters without group metadata.
    return {
        field: forecast.get(field)
        for field in WEATHER_FIELDS
    }


def merge_conditions(previous: dict, forecast: dict):
    # Preserve previous conditions unless a change is reported.
    conditions = previous.copy()

    if forecast.get("visibility") not in (None, ""):
        for field in (
            "visibility",
            "visibility_m",
            "visibility_qualifier"
        ):
            conditions[field] = forecast.get(field)

    if (
        forecast.get("clouds")
        or forecast.get("vertical_visibility") is not None
    ):
        for field in (
            "clouds",
            "ceiling_ft",
            "ceiling_status",
            "vertical_visibility"
        ):
            conditions[field] = forecast.get(field)

    if forecast.get("wind_speed_kt") is not None:
        for field in (
            "wind_direction_deg",
            "wind_speed_kt",
            "wind_gust_kt"
        ):
            conditions[field] = forecast.get(field)
    else:
        for field in (
            "wind_direction_deg",
            "wind_gust_kt"
        ):
            if forecast.get(field) is not None:
                conditions[field] = forecast[field]

    if forecast.get("weather") not in (None, ""):
        conditions["weather"] = forecast["weather"]

    return conditions

def parse_time(value: str):
    time = datetime.fromisoformat(value)

    if time.utcoffset() is None:
        raise ValueError(
            "TAF timestamps must include timezone"
        )

    return time


def unavailable(reason: str):
    return {
        "status": "UNAVAILABLE",
        "reason": reason,
        "prevailing": None,
        "transitions": [],
        "alternatives": []
    }

def get_taf_scenarios(
    taf: dict | None,
    flight_time: datetime
):
    if taf is None:
        return unavailable("TAF unavailable")

    try:
        if flight_time.utcoffset() is None:
            raise ValueError(
                "Flight time must include timezone"
            )

        valid_from = parse_time(taf["valid_from"])
        valid_to = parse_time(taf["valid_to"])

        # Check whether the TAF covers the requested time.
        if not valid_from <= flight_time < valid_to:
            return unavailable(
                "Requested time outside TAF validity"
            )

        # Sort forecast groups chronologically.
        forecasts = sorted(
            taf["forecasts"],
            key=lambda forecast: parse_time(
                forecast["from"]
            )
        )

        current = None
        current_until = None
        transitions = []
        temporary_groups = []

        for forecast in forecasts:
            start = parse_time(forecast["from"])
            end = parse_time(forecast["to"])
            change = forecast.get("change")

            if not valid_from <= start < end <= valid_to:
                raise ValueError(
                    "Invalid forecast interval"
                )

            if change not in (
                None, "FM", "BECMG", "TEMPO", "PROB"
            ):
                raise ValueError(
                    f"Unsupported change type: {change}"
                )

            # Store active temporary or probability groups.
            if change in ("TEMPO", "PROB"):
                if start <= flight_time < end:
                    temporary_groups.append(forecast)

                continue

            # Ignore future prevailing changes.
            if start > flight_time:
                continue

            if transitions:
                raise ValueError(
                    "Overlapping prevailing changes"
                )

            # BASE and FM define new prevailing conditions.
            if change in (None, "FM"):
                current = get_conditions(forecast)
                current_until = end

                continue

            # Process BECMG changes.
            if current is None:
                raise ValueError(
                    "BECMG without previous forecast"
                )

            complete = parse_time(
                forecast["change_complete_time"]
            )

            if not start < complete <= end:
                raise ValueError(
                    "Invalid BECMG completion time"
                )

            target = merge_conditions(
                current,
                forecast
            )

            if flight_time >= complete:
                # The forecast change has completed.
                current = target
                current_until = end

            else:
                # Retain both previous and target conditions.
                transitions.append({
                    "change": "BECMG",
                    "from": forecast["from"],
                    "to": forecast["change_complete_time"],
                    "conditions": target
                })

        if current is None or (
            not transitions
            and flight_time >= current_until
        ):
            return unavailable(
                "No prevailing conditions for requested time"
            )

        # Determine possible background conditions.
        backgrounds = [
            ("PREVAILING", current)
        ]

        backgrounds.extend(
            ("BECMG_TARGET", item["conditions"])
            for item in transitions
        )

        # Apply temporary and probability groups independently.
        alternatives = []

        for forecast in temporary_groups:
            for source, background in backgrounds:
                alternatives.append({
                    "change": forecast["change"],
                    "probability": forecast.get("probability"),
                    "from": forecast["from"],
                    "to": forecast["to"],
                    "background": source,
                    "conditions": merge_conditions(
                        background,
                        forecast
                    )
                })

        return {
            "status": (
                "TRANSITION"
                if transitions
                else "AVAILABLE"
            ),
            "prevailing": current,
            "transitions": transitions,
            "alternatives": alternatives
        }

    except (
        KeyError,
        TypeError,
        ValueError,
        AttributeError
    ) as error:
        return unavailable(str(error))