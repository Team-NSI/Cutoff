"""Local JSON registry with safe paths and atomic writes (single CLI writer)."""

import hashlib
import os
from pathlib import Path
import tempfile

from pydantic import ValidationError

from backend.app.config import Settings
from backend.app.schemas.dataset import Dataset, DatasetRegistry, ValidationReport


class RegistryError(ValueError):
    pass


class DatasetService:
    def __init__(self, settings: Settings):
        self.root = settings.project_root.resolve()
        self.manifest = self._inside(settings.dataset_manifest_path)

    def _inside(self, path: Path) -> Path:
        resolved = path.resolve()
        if not resolved.is_relative_to(self.root):
            raise RegistryError("Path escapes project root")
        return resolved

    def resolve_path(self, relative: str) -> Path:
        # Reuse metadata validation so absolute paths and traversal are rejected.
        Dataset.relative_path(relative)
        return self._inside(self.root / relative)

    def load(self) -> DatasetRegistry:
        try:
            registry = DatasetRegistry.model_validate_json(self.manifest.read_text())
            for entry in registry.datasets:
                if entry.local_path:
                    self.resolve_path(entry.local_path)
            return registry
        except (OSError, ValidationError, ValueError) as exc:
            raise RegistryError("Dataset registry is unreadable or invalid") from exc

    def save(self, registry: DatasetRegistry) -> None:
        # Revalidate model copies and reject symlinks leaving the project.
        checked = DatasetRegistry.model_validate(registry.model_dump())
        for entry in checked.datasets:
            if entry.local_path:
                self.resolve_path(entry.local_path)
        self.manifest.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", dir=self.manifest.parent,
                                             prefix=".manifest-", suffix=".tmp", delete=False) as handle:
                temporary = Path(handle.name)
                handle.write(checked.model_dump_json(indent=2) + "\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, self.manifest)
        finally:
            if temporary and temporary.exists():
                temporary.unlink()

    def get(self, dataset_id: str) -> Dataset | None:
        return next((d for d in self.load().datasets if d.dataset_id == dataset_id), None)

    def register(self, dataset: Dataset) -> Dataset:
        registry = self.load()  # Never replace a corrupt registry with an empty one.
        registry.datasets = [d for d in registry.datasets if d.dataset_id != dataset.dataset_id]
        registry.datasets.append(dataset)
        self.save(registry)
        return dataset

    def update(self, dataset_id: str, **changes) -> Dataset:
        current = self.get(dataset_id)
        if current is None:
            raise KeyError(dataset_id)
        return self.register(Dataset.model_validate({**current.model_dump(), **changes}))

    def fingerprint(self, dataset: Dataset) -> dict:
        if not dataset.local_path:
            raise RegistryError("Dataset has no local file")
        path = self.resolve_path(dataset.local_path)
        if not path.is_file():
            raise RegistryError("Registered local file is missing")
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        return {"file_size_bytes": path.stat().st_size,
                "file_mtime_ns": path.stat().st_mtime_ns,
                "sha256_checksum": digest.hexdigest()}

    def record_validation(self, dataset_id: str, report: ValidationReport) -> Dataset:
        entry = self.get(dataset_id)
        if entry is None:
            raise KeyError(dataset_id)
        try:
            fingerprint = self.fingerprint(entry)
        except RegistryError:
            return self.update(dataset_id, status="unavailable", validation=report,
                               validation_errors=["Registered local file is missing"])
        details = report.details
        changes = {"status": "validated" if report.valid else "invalid",
                   "validation": report, "validation_errors": report.errors,
                   "limitations": list(dict.fromkeys(entry.limitations + report.limitations)), **fingerprint}
        for key in ("crs", "bounding_box"):
            if details.get(key) is not None:
                changes[key] = details[key]
        return self.update(dataset_id, **changes)

    def public_entry(self, entry: Dataset) -> dict:
        result = entry.model_dump(mode="json")
        result["registered_status"] = entry.status
        result["local_file_exists"] = False
        result["validation_current"] = False
        if entry.local_path:
            path = self.resolve_path(entry.local_path)
            exists = path.is_file()
            result["local_file_exists"] = exists
            if not exists:
                result["status"] = "unavailable"
                result["validation_errors"] = list(dict.fromkeys(
                    entry.validation_errors + ["Registered local file is missing"]))
            elif entry.status == "validated":
                stat = path.stat()
                current = stat.st_size == entry.file_size_bytes and stat.st_mtime_ns == entry.file_mtime_ns
                result["validation_current"] = current
                if not current:
                    result["status"] = "downloaded"
                    result["validation_errors"] = ["File changed since validation; validate again"]
        return result

    def availability(self) -> dict:
        entries = [self.public_entry(d) for d in self.load().datasets]
        missing = [d["dataset_id"] for d in entries if d["required"] and d["status"] != "validated"]
        return {"datasets": entries, "missing_required_datasets": missing,
                "ready_for_analysis": bool(entries) and not missing,
                "simulation_ready": False,
                "limitations": ["Availability reports local validation, not scientific suitability or simulation readiness."]}
