"""Register metadata JSON without implying file validation.

Run from the repository root: python -m scripts.register_dataset metadata.json
"""
import argparse
from pathlib import Path

from backend.app.config import get_settings
from backend.app.schemas.dataset import Dataset
from backend.app.services.dataset_service import DatasetService


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("metadata", type=Path, nargs="?")
    parser.add_argument("--planned", action="store_true", help="Register missing planned sources; preserve existing entries")
    args = parser.parse_args()
    service = DatasetService(get_settings())
    if args.planned:
        from backend.app.schemas.dataset import DatasetRegistry
        planned = DatasetRegistry.model_validate_json((service.root / "docs/planned_datasets.json").read_text())
        for dataset in planned.datasets:
            if service.get(dataset.dataset_id) is None:
                service.register(dataset)
                print(f"Registered {dataset.dataset_id}: pending")
        return
    if args.metadata is None:
        parser.error("Provide a metadata JSON file or --planned")
    dataset = Dataset.model_validate_json(args.metadata.read_text())
    if dataset.data_category != "real":
        parser.error("Application datasets must be real. Synthetic fixtures belong only in isolated unit tests.")
    service.register(dataset)
    print(f"Registered {dataset.dataset_id}: {dataset.status}")


if __name__ == "__main__":
    main()
