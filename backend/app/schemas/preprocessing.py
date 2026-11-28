"""Explicit engineering assumptions for reproducible preprocessing, not hazards."""
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class PreprocessingConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scenario_id: str = Field(default="hannes_2025", pattern=r"^[a-z0-9_-]+$")
    metric_crs: Literal["EPSG:3067"] = "EPSG:3067"
    geojson_crs: Literal["EPSG:4326"] = "EPSG:4326"
    road_buffer_metres: Literal[25, 50, 100] = 50
    sensitivity_buffers_metres: tuple[int, ...] = (25, 50, 100)
    acquisition_margin_metres: Literal[500] = 500
    acquisition_extent_path: str = "data/scenarios/hannes_2025_raster_extent.config.json"
    output_dir: str = "data/processed/preprocessing"
    preview_dir: str = "data/results/previews/preprocessing"
    report_path: str = "data/results/preprocessing_report.json"
    zonal_pixel_policy: Literal["pixel_centre"] = "pixel_centre"
    population_inclusion_policy: Literal["full_cells_with_positive_area_intersection"] = "full_cells_with_positive_area_intersection"
    compare_uniform_area_weighting: bool = True
    missing_data_policy: Literal["null_no_imputation_no_zero_fill"] = "null_no_imputation_no_zero_fill"

    @model_validator(mode="after")
    def check_assumptions(self):
        from backend.app.schemas.dataset import Dataset
        if set(self.sensitivity_buffers_metres) != {25, 50, 100} or len(self.sensitivity_buffers_metres) != 3:
            raise ValueError("Sensitivity buffers must contain 25, 50 and 100 metres exactly once")
        for value in (self.acquisition_extent_path, self.output_dir, self.preview_dir, self.report_path):
            Dataset.relative_path(value)
        if not self.output_dir.startswith("data/processed/") or not self.preview_dir.startswith("data/results/previews/") or not self.report_path.startswith("data/results/"):
            raise ValueError("Outputs must stay in derived-data/result directories, never raw storage")
        return self


def load_preprocessing_config(path: Path) -> PreprocessingConfig:
    return PreprocessingConfig.model_validate_json(path.read_text())
