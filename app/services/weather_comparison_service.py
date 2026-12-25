from math import isfinite


def calculate_difference(first, second):
    # Compare only valid numeric values.
    if type(first) not in (int, float):
        return None

    if type(second) not in (int, float):
        return None

    if not isfinite(first) or not isfinite(second):
        return None

    return round(abs(first - second), 1)


def compare_weather(
    open_meteo: dict | None,
    met_norway: dict | None
):
    # Count providers that returned weather data.
    providers_available = sum(
        bool(provider)
        for provider in (open_meteo, met_norway)
    )

    open_meteo = open_meteo or {}
    met_norway = met_norway or {}

    # Compare individual weather parameters.
    differences = {
        "temperature_difference_c": calculate_difference(
            open_meteo.get("temperature_c"),
            met_norway.get("temperature_c")
        ),
        "wind_speed_difference_kt": calculate_difference(
            open_meteo.get("wind_speed_kt"),
            met_norway.get("wind_speed_kt")
        ),
        "cloud_cover_difference": calculate_difference(
            open_meteo.get("cloud_cover"),
            met_norway.get("cloud_cover")
        )
    }

    compared_parameters = sum(
        value is not None
        for value in differences.values()
    )

    return {
        "providers_available": providers_available,
        "comparison_available": compared_parameters > 0,
        "comparison_complete": (
            compared_parameters == len(differences)
        ),
        "compared_parameters": compared_parameters,
        **differences
    }