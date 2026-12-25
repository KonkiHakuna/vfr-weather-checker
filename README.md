
# VFR Weather Checker

A Python-based aviation weather analysis tool designed to identify potential weather-related risks along a planned Visual Flight Rules (VFR) flight route.

The application combines aviation weather reports, meteorological forecasts, geographic calculations and a rule-based evaluation engine to provide a structured overview of expected weather conditions.

## Project Status

The core backend and command-line interface are implemented and working. The project is under active development, with a focus on meteorological accuracy, reliable data processing and transparent handling of incomplete information.

## Features

### Flight Planning

- Airport lookup using ICAO codes
- Departure and arrival time validation
- Cruise altitude input
- Great-circle route generation
- Automatic route point spacing based on flight distance
- Estimated flight time at each route point

### Weather Data

- Integration with Open-Meteo
- Integration with MET Norway
- Integration with AviationWeather.gov
- METAR and TAF retrieval
- Asynchronous weather requests
- Weather provider comparison
- Independent handling of provider failures

### Weather Evaluation

- Visibility assessment
- Surface wind assessment
- Wind gust assessment
- Precipitation assessment
- Estimated wind at cruise altitude
- Airport flight category classification
- Detection of potentially adverse weather conditions
- Overall flight risk aggregation
- Explicit handling of missing and incomplete weather data

### Aviation Weather Interpretation

- METAR and TAF data normalization
- Visibility conversion from statute miles to meters
- Cloud ceiling calculation using reported cloud layers
- Distinction between missing ceiling data and no reported ceiling
- Time-based TAF interpretation
- Prevailing weather conditions
- FM forecast changes
- BECMG transitional periods
- TEMPO temporary conditions
- PROB probability-based scenarios
- Separate evaluation of prevailing and alternative forecast conditions

## System Architecture

```mermaid
flowchart TD
    A[Command-Line Interface] --> B[FastAPI Backend]
    B --> C[Flight Request Validation]
    C --> D[Airport Lookup]
    D --> E[Route Generation]

    E --> F[Open-Meteo]
    E --> G[MET Norway]
    D --> H[AviationWeather.gov]

    F --> I[Weather Comparison]
    G --> I

    H --> J[METAR and TAF Parser]
    J --> K[TAF Timeline Interpretation]

    F --> L[Route Weather Evaluation]
    K --> M[Airport Weather Evaluation]

    L --> N[Overall Flight Evaluation]
    M --> N

    N --> O[Flight Weather Report]
```

## Technologies

| Technology | Purpose |
|---|---|
| Python | Core application logic |
| FastAPI | REST API backend |
| Pydantic | Request validation |
| HTTPX | HTTP communication |
| asyncio | Concurrent weather requests |
| airportsdata | Airport information and coordinates |
| Open-Meteo API | Route weather forecasts |
| MET Norway API | Additional weather forecasts |
| AviationWeather.gov API | METAR and TAF reports |
| Git / GitHub | Version control |

## Project Structure

```text
vfr-weather-checker/
├── app/
│   ├── main.py
│   ├── cli.py
│   ├── schemas/
│   │   └── flight.py
│   ├── services/
│   │   ├── airport_service.py
│   │   ├── route_service.py
│   │   ├── aviation_weather_service.py
│   │   ├── aviation_weather_parser.py
│   │   ├── taf_timeline_service.py
│   │   ├── open_meteo_service.py
│   │   ├── met_weather_service.py
│   │   ├── weather_comparison_service.py
│   │   └── vfr_service.py
│   └── utils/
│       └── geo.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Weather Evaluation

The evaluation engine uses deterministic rules to identify potentially adverse weather conditions.

Each evaluated weather factor receives one of the following risk levels:

| Risk Level | Description |
|---|---|
| LOW | No significant risk detected by the implemented rules |
| MODERATE | Moderately adverse conditions detected |
| HIGH | Significant adverse conditions detected |
| SEVERE | Severe adverse conditions detected |
| UNKNOWN | Insufficient or unavailable information |

The overall risk level represents the highest known risk detected across the evaluated route points and airport forecast scenarios.

These risk levels are project-specific heuristics, not certified aviation safety ratings or calculated accident probabilities.

### Data Completeness

Weather risk and data completeness are evaluated separately.

| Data Status | Description |
|---|---|
| COMPLETE | All currently required evaluation factors are available |
| INCOMPLETE | One or more required factors are missing or unknown |

A LOW risk result does not imply that all relevant weather information is available.

### Flight Categories

The application uses simplified aviation weather categories based on visibility and cloud ceiling.

| Category | Ceiling | Visibility |
|---|---|---|
| VFR | Above 3000 ft AGL or no reported ceiling | Above 5 SM |
| MVFR | 1000–3000 ft AGL | 3–5 SM |
| IFR | 500–999 ft AGL | 1 to below 3 SM |
| LIFR | Below 500 ft AGL | Below 1 SM |
| UNKNOWN | Insufficient information | Insufficient information |

The more restrictive known weather condition determines the detected limitation.

A complete flight category requires sufficient information about both visibility and ceiling.

When ceiling data is unavailable, the application may identify a visibility-based limitation while keeping the complete flight category UNKNOWN.

These categories describe meteorological conditions and do not determine compliance with applicable VFR regulations or airspace-specific VMC minima.

### TAF Scenario Evaluation

TAF forecasts are interpreted according to the requested flight time.

The application distinguishes between:

- Prevailing conditions
- Forecast changes beginning at a specified time (FM)
- Gradual changes (BECMG)
- Temporary conditions (TEMPO)
- Probability-based scenarios (PROB)

During a BECMG transition, both the reference conditions and the forecast target are considered.

Temporary and probability-based conditions are evaluated separately from prevailing weather.

The airport evaluation reports the prevailing category, worst classified scenario, timeline status and highest detected risk.

### Cruise Altitude Weather

The application retrieves wind forecasts from available atmospheric pressure levels.

The pressure level with a geopotential height closest to the requested cruise altitude is selected.

This provides an approximation of wind conditions at the planned altitude. Interpolation between pressure levels is planned for future development.

## Installation

Clone the repository:

```bash
git clone https://github.com/KonkiHakuna/vfr-weather-checker.git
cd vfr-weather-checker
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate the virtual environment.

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Linux or macOS:

```bash
source .venv/bin/activate
```

Install the dependencies:

```bash
python -m pip install -r requirements.txt
```

## Running the Application

The application requires two terminals.

### Terminal 1 — FastAPI Backend

Start the backend:

```bash
python -m uvicorn app.main:app --reload
```

The API is available at:

```text
http://127.0.0.1:8000
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

### Terminal 2 — Command-Line Interface

Activate the virtual environment and run:

```bash
python -m app.cli
```

Choose one of the available display modes:

- Normal — basic flight weather summary
- Detailed — airport evaluations, forecast scenarios and individual weather factors

## API Reference

### Health Check

```http
GET /health
```

### Flight Weather Check

```http
POST /api/v1/flights/check
```

Example request:

```json
{
  "departure": {
    "icao": "EPWA",
    "time": "2026-12-26T10:00:00+00:00"
  },
  "arrival": {
    "icao": "EPWR",
    "time": "2026-12-26T12:00:00+00:00"
  },
  "cruise_altitude_ft": 3500
}
```

The example illustrates the request structure. Use flight times covered by currently available forecasts.

The response includes:

- Departure and arrival weather reports
- Airport weather evaluations
- TAF forecast scenarios
- Route coordinates and estimated times
- Weather forecasts at individual route points
- Weather provider comparisons
- Overall risk and data completeness information
- Detected weather issues

## Example Output

The following example comes from a development test using the EPWA–EPWR route.

```text
========== FLIGHT SUMMARY ==========
Route: EPWA -> EPWR
Cruise altitude: 3500 ft
Detected risk: SEVERE
Data status: INCOMPLETE

WARNING: Weather assessment is incomplete.
- Flight category unknown at 8 route point(s)

Route points: 8

Risk summary:
LOW: 4 | MODERATE: 0 | HIGH: 2 | SEVERE: 2 | UNKNOWN: 0
```

Example airport evaluation:

```text
EPWA:
  Timeline status: AVAILABLE
  Prevailing/reference category: MVFR
  Worst classified scenario: LIFR
  Risk: SEVERE
  Data status: INCOMPLETE
  PROB40: LIFR
```

Actual results depend on flight parameters, forecast model output and data availability.

## Current Limitations

- Route weather evaluation currently relies primarily on Open-Meteo.
- MET Norway is used for forecast comparison, not full independent risk evaluation.
- Route cloud ceiling information is currently unavailable.
- Cruise-altitude wind is approximated using the nearest available pressure level.
- Weather phenomena are not yet comprehensively evaluated.
- Surface weather forecasts do not represent all atmospheric conditions at cruise altitude.
- The evaluation uses simplified, project-specific risk thresholds.
- Aircraft-specific operating limitations are not included.
- Routes are simplified and do not account for airspace restrictions, terrain clearance or operational requirements.
- Automated regression testing and forecast accuracy validation are currently planned.

## Development Roadmap

### Weather Evaluation

- [x] Weather risk and data completeness separation
- [x] Weather provider failure handling
- [x] METAR and TAF data normalization
- [x] Scenario-based TAF interpretation
- [ ] Comprehensive weather phenomena interpretation
- [ ] Improved meteorological value validation
- [ ] Improved wind gust interpretation
- [ ] Automated unit and regression tests

### Route Weather Analysis

- [ ] Wind interpolation between pressure levels
- [ ] Headwind and tailwind calculation
- [ ] Crosswind analysis
- [ ] Temperature at cruise altitude
- [ ] Improved cloud ceiling estimation
- [ ] Freezing level and potential icing information
- [ ] Improved weather provider comparison

### Application Development

- [ ] SIGMET and AIRMET integration
- [ ] Waypoint-based route planning
- [ ] Aircraft-specific parameters
- [ ] Continuous integration with GitHub Actions
- [ ] Web-based graphical interface
- [ ] Interactive route visualization
- [ ] Exportable weather reports

## Data Sources and References

- [Aviation Weather Center](https://aviationweather.gov/)
- [Aviation Weather Center — Graphical Forecasts for Aviation Help](https://aviationweather.gov/gfa/help/)
- [Open-Meteo API Documentation](https://open-meteo.com/en/docs)
- [MET Norway Weather API](https://api.met.no/)
- [EASA](https://www.easa.europa.eu/)

## Disclaimer

This project is intended for educational and software development purposes only.

It is not a certified aviation weather briefing service, operational flight planning system or substitute for pilot judgment.

Weather forecasts may contain errors, incomplete information and uncertainty.

A LOW risk result does not guarantee safe flight conditions.

Always use official aviation weather information, applicable aviation regulations, aircraft-specific operating limitations and appropriate flight planning procedures.