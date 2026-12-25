from math import isfinite


STATUTE_MILE_TO_METERS = 1609.344


def parse_visibility(visibility):
    # Missing visibility value.
    if visibility is None or visibility == "":
        return {
            "visibility_m": None,
            "visibility_qualifier": "UNKNOWN"
        }

    qualifier = "REPORTED"

    if isinstance(visibility, str):
        visibility = visibility.strip()

        # Handle lower-bound values such as "6+".
        if visibility.endswith("+"):
            visibility = visibility[:-1]
            qualifier = "AT_LEAST"

        try:
            visibility = float(visibility)
        except ValueError:
            visibility = None

    # Reject invalid numeric values.
    if (
        type(visibility) not in (int, float)
        or not isfinite(visibility)
        or visibility < 0
    ):
        return {
            "visibility_m": None,
            "visibility_qualifier": "UNKNOWN"
        }

    return {
        "visibility_m": (
            visibility * STATUTE_MILE_TO_METERS
        ),
        "visibility_qualifier": qualifier
    }

CEILING_COVERS = ("BKN", "OVC", "VV", "OVX")

NON_CEILING_COVERS = (
    "FEW", "SCT", "CLR",
    "SKC", "NSC", "NCD"
)

def parse_ceiling(clouds):
    # No cloud information provided.
    if not clouds:
        return {
            "ceiling_ft": None,
            "ceiling_status": "UNKNOWN"
        }

    ceiling_bases = []
    incomplete_data = False

    for cloud in clouds:
        cover = cloud.get("cover")
        base = cloud.get("base")

        if cover in CEILING_COVERS:
            if (
                type(base) in (int, float)
                and isfinite(base)
                and base >= 0
            ):
                ceiling_bases.append(base)
            else:
                incomplete_data = True

        elif cover not in NON_CEILING_COVERS:
            incomplete_data = True

    ceiling = min(ceiling_bases) if ceiling_bases else None

    if incomplete_data:
        status = "UNKNOWN"
    elif ceiling is not None:
        status = "REPORTED"
    else:
        status = "NO_REPORTED_CEILING"

    return {
        "ceiling_ft": ceiling,
        "ceiling_status": status
    }