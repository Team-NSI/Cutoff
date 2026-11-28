"""Offline preprocessing of verified real inputs; never acquires external data."""
import argparse
import json

from backend.app.config import get_settings
from backend.app.schemas.preprocessing import load_preprocessing_config, PreprocessingConfig
from backend.app.services.preprocessing_service import run_preprocessing


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--buffer", type=int, choices=[25, 50, 100], help="Select default road buffer; all sensitivity widths are retained")
    args = parser.parse_args()
    settings = get_settings()
    config = load_preprocessing_config(settings.preprocessing_config_path)
    if args.buffer:
        config = PreprocessingConfig.model_validate({**config.model_dump(), "road_buffer_metres": args.buffer})
    report, reused = run_preprocessing(settings, config)
    print(json.dumps({"run_id": report["run_id"], "reused": reused,
        "directed_edges": report["roads"]["directed_edges"], "physical_segments": report["roads"]["physical_segments"],
        "population": report["population"], "weather": report["weather"]["event_period"],
        "report": config.report_path}, indent=2))


if __name__ == "__main__":
    main()
