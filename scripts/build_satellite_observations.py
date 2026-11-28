"""Offline-only radar comparison; never authenticates or downloads imagery."""
import json
from backend.app.config import Settings
from backend.app.services.satellite_service import build_satellite

if __name__=='__main__':
    report,reused=build_satellite(Settings())
    print(json.dumps({'run_id':report['run_id'],'reused_existing_generation':reused,
        'coverage':report['coverage'],'roads':report['roads'],'statistics':report['statistics']}))
