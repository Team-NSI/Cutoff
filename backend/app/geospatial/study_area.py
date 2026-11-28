"""Small development-area geometry; all buffers are calculated in metres."""

from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field, model_validator
from pyproj import CRS, Transformer
from shapely import transform
from shapely.geometry import Point

from backend.app.config import PROJECT_ROOT


class StudyArea(BaseModel):
    country: str = "Finland"
    region: str = "Pirkanmaa"
    development_area: str = "Pirkkala"
    centre_latitude: float = Field(default=61.465, ge=-90, le=90)
    centre_longitude: float = Field(default=23.645, ge=-180, le=180)
    radius_metres: float = Field(default=1000, gt=0)
    metric_crs: str = "EPSG:3067"
    geographic_crs: str = "EPSG:4326"

    @model_validator(mode="after")
    def check_crs(self):
        metric = CRS.from_user_input(self.metric_crs)
        if not metric.is_projected or any(axis.unit_name != "metre" for axis in metric.axis_info):
            raise ValueError("Metric buffers require a projected CRS with metre units")
        if CRS.from_user_input(self.geographic_crs) != CRS.from_epsg(4326):
            raise ValueError("Geographic outputs must use EPSG:4326")
        return self

    def geometry(self, crs: str = "EPSG:3067"):
        # always_xy means longitude/easting first, latitude/northing second.
        to_metric = Transformer.from_crs("EPSG:4326", self.metric_crs, always_xy=True)
        centre = transform(Point(self.centre_longitude, self.centre_latitude),
                           to_metric.transform, interleaved=False)
        buffered = centre.buffer(self.radius_metres)
        return transform(buffered, Transformer.from_crs(self.metric_crs, crs, always_xy=True).transform,
                         interleaved=False)


class Scenario(BaseModel):
    scenario_id: str
    name: str
    study_area: StudyArea
    event_start: date
    event_end: date
    weather_start: date
    weather_end: date
    timezone: str = "Europe/Helsinki"
    scenario_type: str = "historical weather replay"
    limitations: list[str]

    @model_validator(mode="after")
    def check_dates(self):
        ZoneInfo(self.timezone)
        if self.event_start > self.event_end or self.weather_start > self.weather_end:
            raise ValueError("Scenario date intervals must be ordered")
        if self.weather_start > self.event_start or self.weather_end < self.event_end:
            raise ValueError("Weather window must include the event interval")
        return self

    def weather_window_utc(self) -> tuple[datetime, datetime]:
        """Inclusive local dates become a half-open UTC interval [start, end)."""
        tz = ZoneInfo(self.timezone)
        start = datetime.combine(self.weather_start, time.min, tz)
        end = datetime.combine(self.weather_end + timedelta(days=1), time.min, tz)
        return start.astimezone(timezone.utc), end.astimezone(timezone.utc)


def load_scenario(path: Path | None = None) -> Scenario:
    return Scenario.model_validate_json(
        (path or PROJECT_ROOT / "data/scenarios/hannes_2025.json").read_text()
    )
