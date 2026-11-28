"""Analyze an existing saved simulation; never generate disruption assumptions."""
import argparse
import json
from backend.app.config import get_settings
from backend.app.schemas.impact import ImpactRequest
from backend.app.services.impact_service import create_impact


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('simulation_id'); p.add_argument('--reference-node',action='append',default=[])
    p.add_argument('--direction',choices=['outbound','inbound','both'],default='both')
    args=p.parse_args()
    result,reused=create_impact(get_settings(),ImpactRequest(simulation_id=args.simulation_id,
        reference_node_ids=args.reference_node,accessibility_direction=args.direction))
    print(json.dumps({'reused':reused,'summary':result['summary']},indent=2))


if __name__=='__main__': main()
