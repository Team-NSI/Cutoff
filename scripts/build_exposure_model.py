"""Build deterministic exposure artifacts from verified local real data only."""
import json
from backend.app.config import get_settings
from backend.app.services.exposure_service import run_exposure_model


def main():
    report,reused=run_exposure_model(get_settings())
    print(json.dumps({'run_id':report['run_id'],'reused':reused,'peak_summary':report['peak_summary'],
        'classification_reference':report['classification_reference'],'temporal_overview':report['temporal_overview'],
        'outputs':report['outputs'],'previews':report['previews']},indent=2))


if __name__=='__main__':
    main()
