"""Versioned heuristic configuration and read-only exposure response contracts."""
from datetime import datetime
from typing import Literal
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

LIMITATIONS = [
    'Relative wind–vegetation exposure index, not a calibrated failure/tree-fall probability, closure or total storm hazard.',
    'One contextual FMI station does not measure spatial road-level wind; historical observations are not forecasts.',
    'Gust direction is unknown; ordinary wind direction is supporting context only.',
    'TCD 2018, Luke 2023, OSM 2026 and weather 2025 combine different reference years.',
    'Buffers and wind normalization references are configurable engineering assumptions, not validated failure thresholds.',
    'Height is optional supporting evidence; missing height is never imputed or included in the primary score.',
    'No observed road closures have been acquired for calibration. Geometry-derived physical references are not surveyed assets.',
    'Small network extent, native pixel-centre samples and overlapping buffers limit interpretation; no affected population is calculated.',
]
REQUIRED_SOURCES = ('osm_roads','tree_cover_density','fmi_weather','road_features',
    'hannes_observations','hannes_weather_summary','preprocessing_report',
    'baseline_network','physical_segment_mapping','network_model_report')


class ExposureConfig(BaseModel):
    model_config = ConfigDict(extra='forbid')
    model_id: Literal['wind_vegetation_exposure'] = 'wind_vegetation_exposure'
    model_version: Literal['1.0.0'] = '1.0.0'
    scenario_id: str = 'hannes_2025'
    station_id: str = '101118'
    event_start_utc: AwareDatetime = datetime.fromisoformat('2025-12-26T22:00:00+00:00')
    event_end_exclusive_utc: AwareDatetime = datetime.fromisoformat('2025-12-28T22:00:00+00:00')
    road_buffer_metres: Literal[25,50,100] = 50
    supported_buffer_metres: tuple[Literal[25,50,100],...] = (25,50,100)
    wind_reference_mps: float = Field(default=35,gt=0,allow_inf_nan=False)
    sensitivity_references_mps: tuple[float,...] = (25,35,45)
    tree_cover_statistic: Literal['mean_valid_percentage'] = 'mean_valid_percentage'
    missing_data_policy: Literal['required_missing_unavailable_optional_height_null'] = 'required_missing_unavailable_optional_height_null'
    classification_policy: Literal['fixed_peak_positive_tertiles_zero_separate'] = 'fixed_peak_positive_tertiles_zero_separate'
    source_dataset_requirements: tuple[str,...] = REQUIRED_SOURCES
    scientific_limitations: list[str] = Field(default_factory=lambda:LIMITATIONS.copy())

    @model_validator(mode='after')
    def valid_configuration(self):
        import math
        if self.event_start_utc >= self.event_end_exclusive_utc:
            raise ValueError('Event window must be ordered and half-open')
        if set(self.supported_buffer_metres)!={25,50,100} or len(self.supported_buffer_metres)!=3:
            raise ValueError('Retain each 25/50/100 m buffer sensitivity exactly once')
        if len(set(self.sensitivity_references_mps))!=len(self.sensitivity_references_mps) or not {25,35,45} <= set(self.sensitivity_references_mps):
            raise ValueError('Retain the 25/35/45 m/s sensitivity references')
        if not all(math.isfinite(v) and v>0 for v in self.sensitivity_references_mps):
            raise ValueError('Sensitivity references must be positive and finite')
        if set(self.source_dataset_requirements)!=set(REQUIRED_SOURCES):
            raise ValueError('Required source provenance cannot be omitted')
        return self


class ExposureStatus(BaseModel):
    status: Literal['not_run','stale','validated']
    exposure_ready: bool
    simulation_ready: Literal[False] = False
    run_id: str | None = None
    reasons: list[str]


class ExposureSummaryResponse(BaseModel):
    run_id: str
    configuration: ExposureConfig
    classification_reference: dict
    summary: dict
    limitations: list[str]
    exposure_ready: Literal[True] = True
    simulation_ready: Literal[False] = False


class ExposureCollection(BaseModel):
    type: Literal['FeatureCollection'] = 'FeatureCollection'
    features: list[dict]
    total: int
    offset: int
    limit: int
    timestamp_utc: str
    classification_reference: dict
    model_version: str
    limitations: list[str]
    exposure_ready: Literal[True] = True
    simulation_ready: Literal[False] = False


class ExposureSeriesResponse(BaseModel):
    run_id: str
    physical_segment_id: str | None = None
    observations: list[dict]
    total: int
    offset: int
    limit: int
    classification_reference: dict
    limitations: list[str]
    simulation_ready: Literal[False] = False


class ExposureSensitivityResponse(BaseModel):
    run_id: str
    comparisons: list[dict]
    classification_reference: dict
    limitations: list[str]
    simulation_ready: Literal[False] = False
