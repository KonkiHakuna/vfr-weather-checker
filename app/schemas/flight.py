from datetime import datetime, timezone

from pydantic import (
    BaseModel,
    Field,
    field_validator,
    model_validator
)


class AirportTime(BaseModel):
    # Accept four-letter ICAO airport codes.
    icao: str = Field(pattern=r"^[A-Z]{4}$")
    time: datetime

    @field_validator("icao", mode="before")
    @classmethod
    def normalize_icao(cls, value):
        if isinstance(value, str):
            return value.strip().upper()

        return value

    @field_validator("time")
    @classmethod
    def normalize_time(cls, value: datetime):
        # Require explicit timezone information.
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError(
                "Flight time must include timezone information"
            )

        return value.astimezone(timezone.utc)


class FlightCheckRequest(BaseModel):
    departure: AirportTime
    arrival: AirportTime

    # Cruise altitude must be positive.
    cruise_altitude_ft: int = Field(gt=0)

    @model_validator(mode="after")
    def validate_times(self):
        if self.arrival.time <= self.departure.time:
            raise ValueError(
                "Arrival time must be later than departure time"
            )

        return self