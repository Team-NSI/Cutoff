"""Metadata-only CDSE OAuth/Catalog check. Never requests imagery or persists tokens."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import requests
from dotenv import dotenv_values
from shapely.geometry import mapping

from backend.app.config import PROJECT_ROOT
from backend.app.geospatial.study_area import load_scenario

TOKEN_URL = 'https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token'
SEARCH_URL = 'https://sh.dataspace.copernicus.eu/catalog/v1/search'


class ProviderError(RuntimeError):
    """Sanitized error: never include provider bodies, requests, credentials or headers."""


def post_json(session, url, **kwargs):
    try:
        response = session.post(url, timeout=(10, 45), allow_redirects=False, **kwargs)
    except requests.RequestException:
        raise ProviderError('Provider connection failed; no response body or credentials recorded') from None
    if response.status_code != 200:
        raise ProviderError(f'Provider request failed with HTTP {response.status_code}; body suppressed')
    try:
        value = response.json()
    except ValueError:
        raise ProviderError('Provider returned invalid JSON; body suppressed') from None
    return value


def search_catalog(session, token, geometry, interval, max_pages=10):
    body = {'collections': ['sentinel-1-grd'], 'intersects': geometry,
            'datetime': interval, 'limit': 100}
    items = []
    pages = 0
    seen = set()
    while pages < max_pages:
        result = post_json(session, SEARCH_URL, json=body,
                           headers={'Authorization': f'Bearer {token}'})
        pages += 1
        features = result.get('features')
        if not isinstance(features, list):
            raise ProviderError('Catalog response has no feature list')
        items.extend(features)
        cursor = result.get('context', {}).get('next')
        if cursor is None:
            return items, pages
        marker = json.dumps(cursor, sort_keys=True)
        if marker in seen:
            raise ProviderError('Catalog repeated a pagination cursor')
        seen.add(marker)
        body['next'] = cursor
    raise ProviderError('Catalog pagination exceeded bounded ten-page budget; search incomplete')


def run():
    values = dotenv_values(PROJECT_ROOT / '.env', interpolate=False)
    credentials = {k: os.environ.get(k, values.get(k)) for k in ('CDSE_CLIENT_ID', 'CDSE_CLIENT_SECRET')}
    missing = [k for k, v in credentials.items() if not v or not v.strip()]
    if missing:
        raise ProviderError('Configure local variables: ' + ', '.join(missing))
    scenario = load_scenario()
    geometry = mapping(scenario.study_area.geometry('EPSG:4326'))
    interval = '2025-12-12T00:00:00Z/2026-01-13T00:00:00Z'
    with requests.Session() as session:
        auth = post_json(session, TOKEN_URL, data={'grant_type': 'client_credentials',
                         'client_id': credentials['CDSE_CLIENT_ID'], 'client_secret': credentials['CDSE_CLIENT_SECRET']})
        token = auth.get('access_token')
        if not isinstance(token, str) or not token:
            raise ProviderError('OAuth response lacks a valid access token; body suppressed')
        items, pages = search_catalog(session, token, geometry, interval)
        # Only public STAC metadata is persisted. OAuth response/headers never leave memory.
        report = {'retrieved_at': datetime.now(timezone.utc).isoformat(), 'authentication':
                  {'success': True, 'token_endpoint': TOKEN_URL, 'grant_type': 'client_credentials'},
                  'catalog_endpoint': SEARCH_URL, 'scenario_id': scenario.scenario_id,
                  'search_interval_utc': interval, 'event_interval_utc_half_open':
                  ['2025-12-26T22:00:00Z', '2025-12-28T22:00:00Z'],
                  'aoi': geometry, 'pages': pages, 'feature_count': len(items),
                  'imagery_downloaded': False, 'features': items}
    destination = PROJECT_ROOT / 'data/results/catalog_checks' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    destination.mkdir(parents=True, exist_ok=False)
    (destination / 'catalog.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    print(json.dumps({'authentication_success': True, 'catalog_pages': pages, 'acquisitions': len(items),
                      'report': str(destination.relative_to(PROJECT_ROOT) / 'catalog.json'), 'imagery_downloaded': False}))


if __name__ == '__main__':
    try:
        run()
    except ProviderError as exc:
        print(json.dumps({'success': False, 'error': str(exc)}))
        raise SystemExit(1) from None
