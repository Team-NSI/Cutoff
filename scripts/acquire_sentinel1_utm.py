"""Explicitly approved UTM34 before/after pair, no paid retries or other acquisitions."""
import json,os
import requests
from dotenv import dotenv_values
from backend.app.config import Settings,PROJECT_ROOT
from backend.app.services.sentinel1_crs_acquisition import acquire_utm_pair,ROOT
from scripts.check_sentinel1_catalog import post_json,TOKEN_URL,ProviderError


def main():
    settings=Settings();root=settings.project_root/ROOT
    if all((root/label/'metadata.json').exists() for label in ['before','after']):
        result=acquire_utm_pair(settings,None)
    else:
        if any((root/label/'attempt.json').exists() and not (root/label/'metadata.json').exists() for label in ['before','after']):
            raise ProviderError('Unvalidated UTM attempt exists; no authentication or paid retry')
        values=dotenv_values(PROJECT_ROOT/'.env',interpolate=False)
        credentials={key:os.environ.get(key,values.get(key)) for key in ['CDSE_CLIENT_ID','CDSE_CLIENT_SECRET']}
        if any(not v for v in credentials.values()):raise ProviderError('Configure CDSE_CLIENT_ID and CDSE_CLIENT_SECRET')
        with requests.Session() as session:
            auth=post_json(session,TOKEN_URL,data={'grant_type':'client_credentials','client_id':credentials['CDSE_CLIENT_ID'],'client_secret':credentials['CDSE_CLIENT_SECRET']})
            token=auth.get('access_token')
            if not token:raise ProviderError('OAuth unavailable; no Process request')
            result=acquire_utm_pair(settings,session,token,tuple(credentials.values()))
    print(json.dumps({'directory':str(result.relative_to(settings.project_root)),'validated_scenes':2}))


if __name__=='__main__':
    try:main()
    except ProviderError as exc:
        print(str(exc));raise SystemExit(1) from None
