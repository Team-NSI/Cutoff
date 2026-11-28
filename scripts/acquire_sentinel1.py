"""Acquire only the explicitly approved descending pair; durable no-retry policy."""
import json
import os
import requests
from dotenv import dotenv_values
from backend.app.config import Settings, PROJECT_ROOT
from backend.app.services.sentinel1_acquisition import acquire_pair
from scripts.check_sentinel1_catalog import post_json,TOKEN_URL,ProviderError


def main():
    # Complete cached pairs need no credentials or network, including on reruns.
    settings=Settings()
    root=settings.project_root/'data/raw/copernicus/sentinel1/approved_descending_153_20251217_20251229'
    if all((root/f'{label}.metadata.json').is_file() for label in ['before','after']):
        with requests.Session() as session:
            result=acquire_pair(settings,None,session)
    else:
        if any((root/f'{label}.attempt.json').exists() and not (root/f'{label}.metadata.json').exists() for label in ['before','after']):
            raise ProviderError('Prior unvalidated Process attempt exists; no authentication, catalogue or paid retry performed')
        values=dotenv_values(PROJECT_ROOT/'.env',interpolate=False)
        credentials={k:os.environ.get(k,values.get(k)) for k in ['CDSE_CLIENT_ID','CDSE_CLIENT_SECRET']}
        if any(not v for v in credentials.values()): raise ProviderError('Configure CDSE_CLIENT_ID and CDSE_CLIENT_SECRET locally')
        with requests.Session() as session:
            auth=post_json(session,TOKEN_URL,data={'grant_type':'client_credentials',
                'client_id':credentials['CDSE_CLIENT_ID'],'client_secret':credentials['CDSE_CLIENT_SECRET']})
            token=auth.get('access_token')
            if not isinstance(token,str) or not token: raise ProviderError('OAuth token unavailable; response suppressed')
            result=acquire_pair(settings,token,session)
    print(json.dumps({'local_acquisition_directory':str(result.relative_to(settings.project_root))}))


if __name__=='__main__':
    try: main()
    except ProviderError as exc:
        print(str(exc))
        raise SystemExit(1) from None
    except (ValueError,OSError,KeyError):
        print('Acquisition stopped: validation/provider error or prior attempt exists. No automatic retry. Inspect sanitized local evidence.')
        raise SystemExit(1) from None
