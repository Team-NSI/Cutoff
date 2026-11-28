"""Dataset provenance, explicit unknowns, and validation evidence."""

from datetime import datetime
from pathlib import PurePosixPath
from typing import Any, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, HttpUrl, model_validator, field_validator

DatasetStatus = Literal["pending", "downloaded", "validated", "invalid", "unavailable"]


class ValidationReport(BaseModel):
    valid: bool
    checked_at: AwareDatetime
    kind: str
    errors: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    details: dict[str, Any] = Field(default_factory=dict)


class Dataset(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dataset_id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]*$")
    name: str
    provider: str | None = None
    description: str | None = None
    source_url: HttpUrl | None = None
    acquisition_method: str | None = None
    local_path: str | None = None
    file_format: str | None = None
    data_category: Literal["real", "synthetic", "simulated"]
    status: DatasetStatus = "pending"
    acquisition_timestamp: AwareDatetime | None = None
    observation_start: AwareDatetime | None = None
    observation_end: AwareDatetime | None = None
    reference_year: int | None = Field(default=None, ge=1800, le=2200)
    product_version: str | None = None
    spatial_coverage: str | None = None
    bounding_box: tuple[float, float, float, float] | None = None
    crs: str | None = None
    spatial_resolution: str | None = None
    units: dict[str, str | None] | None = None
    file_size_bytes: int | None = Field(default=None, ge=0)
    sha256_checksum: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    license: str | None = None
    attribution: str | None = None
    validation_errors: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    validation: ValidationReport | None = None
    # Additional provenance is explicit; original acquisition times may remain unknown.
    provenance: dict[str, Any] = Field(default_factory=dict)
    representation: Literal["source", "derived"] | None = None
    required: bool = False
    file_mtime_ns: int | None = None

    @field_validator("local_path")
    @classmethod
    def relative_path(cls, value):
        if value is not None:
            p = PurePosixPath(value)
            if not value or p.is_absolute() or ".." in p.parts or "\\" in value or ":" in value:
                raise ValueError("local_path must be a safe project-relative path")
        return value

    @model_validator(mode="after")
    def consistency(self):
        if self.observation_start and self.observation_end and self.observation_end < self.observation_start:
            raise ValueError("observation_end precedes observation_start")
        if self.status in {"downloaded", "validated"} and not self.local_path:
            raise ValueError("downloaded/validated entries require a local_path")
        if self.status == "validated" and (not self.validation or not self.validation.valid):
            raise ValueError("validated status requires a successful validation report")
        if self.bounding_box:
            import math
            x1, y1, x2, y2 = self.bounding_box
            if not all(math.isfinite(v) for v in self.bounding_box) or x1 > x2 or y1 > y2:
                raise ValueError("invalid bounding box")
        return self


class DatasetRegistry(BaseModel):
    model_config = ConfigDict(extra="forbid")
    datasets: list[Dataset] = Field(default_factory=list)

    @model_validator(mode="after")
    def unique_ids(self):
        ids = [d.dataset_id for d in self.datasets]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate dataset IDs in registry")
        return self
