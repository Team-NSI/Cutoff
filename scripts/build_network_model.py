"""Build a real-data baseline network offline; no acquisition or simulation."""
import json
from backend.app.config import get_settings
from backend.app.services.network_service import run_network_model


def main():
    report,reused = run_network_model(get_settings())
    print(json.dumps({'run_id':report['run_id'],'reused':reused,'topology':report['topology'],
        'population':report['population'],'outputs':report['outputs'],'previews':report['previews']},indent=2))


if __name__ == '__main__':
    main()
