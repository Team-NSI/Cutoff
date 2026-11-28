"""Run an explicitly supplied defensive exercise, or a no-disruption baseline check."""
import argparse
import json
from pathlib import Path
from backend.app.config import get_settings
from backend.app.schemas.simulation import SimulationRequest
from backend.app.services.simulation_service import create_simulation,summary_of
from backend.app.services.exposure_service import read_artifact


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    selection=parser.add_mutually_exclusive_group(required=True)
    selection.add_argument('--request',type=Path,help='JSON request with explicit physical IDs and hypothetical reasons')
    selection.add_argument('--baseline',action='store_true',help='Verify the real baseline with no availability changes at the acquired peak timestamp')
    args=parser.parse_args(); settings=get_settings()
    if args.baseline:
        data=read_artifact(settings,'exposure_summary')
        request=SimulationRequest(scenario_id=data['configuration']['scenario_id'],scenario_type='baseline',
            weather_timestamp=data['peak_summary']['weather']['timestamp_utc'],model_configuration_version='1.0.0',
            description='Baseline engineering verification with no hypothetical road availability changes.')
    else: request=SimulationRequest.model_validate_json(args.request.read_text())
    result,reused=create_simulation(settings,request)
    print(json.dumps({'reused':reused,'result':summary_of(result)},indent=2))


if __name__=='__main__':
    main()
