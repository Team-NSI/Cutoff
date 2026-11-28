"""Exactly one specifically authorised before-only recovery; refuses reruns pre-auth."""
import json
import os
import requests
from dotenv import dotenv_values
from backend.app.config import Settings,PROJECT_ROOT
from backend.app.services.sentinel1_recovery import recover_before,RECOVERY_DIR
from scripts.check_sentinel1_catalog import post_json,TOKEN_URL,ProviderError


def main():
    settings=Settings();directory=settings.project_root/RECOVERY_DIR
    if (directory/'attempt.json').exists(): raise ProviderError('Recovery already attempted; no authentication or Process retry')
    values=dotenv_values(PROJECT_ROOT/'.env',interpolate=False)
    credentials={key:os.environ.get(key,values.get(key)) for key in ['CDSE_CLIENT_ID','CDSE_CLIENT_SECRET']}
    if any(not value for value in credentials.values()): raise ProviderError('Configure CDSE_CLIENT_ID and CDSE_CLIENT_SECRET locally')
    with requests.Session() as session:
        auth=post_json(session,TOKEN_URL,data={'grant_type':'client_credentials',
             'client_id':credentials['CDSE_CLIENT_ID'],'client_secret':credentials['CDSE_CLIENT_SECRET']})
        token=auth.get('access_token')
        if not isinstance(token,str) or not token: raise ProviderError('OAuth failed; no Process call')
        print(json.dumps(recover_before(settings,session,token,tuple(credentials.values()))))


if __name__=='__main__':
    try: main()
    except ProviderError as exc:
        print(str(exc));raise SystemExit(1) from None
