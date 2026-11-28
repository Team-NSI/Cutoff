"""Summarize actual acquired raster metadata; never creates or estimates values."""
import json
from backend.app.config import get_settings
from backend.app.services.dataset_service import DatasetService


def main():
    service = DatasetService(get_settings())
    rows = []
    for key in ("tree_cover_density", "ghsl_population", "luke_forest"):
        entry = service.get(key)
        if entry and entry.validation:
            rows.append({"dataset_id": key, "filename": entry.local_path,
                "file_size_bytes": entry.file_size_bytes, "sha256": entry.sha256_checksum,
                "provider": entry.provider, "product_version": entry.product_version,
                "reference_year": entry.reference_year, "units": entry.units,
                "source_url": str(entry.source_url), "validation": entry.validation.model_dump(mode="json"),
                "limitations": entry.limitations, "preview": f"data/results/previews/{key}.png"})
    output = service.root / "data/results/raster_metadata_summary.json"
    output.write_text(json.dumps(rows, indent=2) + "\n")
    print(output.relative_to(service.root))


if __name__ == "__main__":
    main()
