"""Generate a deterministic local draft from an existing verified impact, without inference."""
import argparse
import json
from backend.app.config import get_settings
from backend.app.schemas.preparedness import PlanRequest
from backend.app.services.preparedness_service import create_plan,compatible_impacts
from backend.app.services.dataset_service import DatasetService


def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--impact-id',help='Existing impact ID; default selects a compatible existing baseline impact')
 args=parser.parse_args(); settings=get_settings(); service=DatasetService(settings)
 impact_id=args.impact_id
 if not impact_id:
  from backend.app.services.impact_service import read_impact
  from backend.app.services.simulation_service import read_simulation
  matches=[i for i in compatible_impacts(service) if read_simulation(service,read_impact(service,i)['summary']['simulation_id'])['request']['scenario_type']=='baseline']
  if not matches: raise ValueError('No compatible existing baseline impact available; supply an existing impact ID')
  impact_id=matches[-1]
 result,reused=create_plan(settings,PlanRequest(impact_id=impact_id))
 print(json.dumps({'reused':reused,**result},indent=2))


if __name__=='__main__': main()
