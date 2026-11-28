"""Bounded LIPAS public listing acquisition; requires explicit prior user approval."""
import argparse
from datetime import datetime,timezone
import json
from backend.app.config import get_settings
from backend.app.services.dataset_service import DatasetService
from backend.app.geospatial.raster_io import sha256
from backend.app.services.preprocessing_service import atomic_json
from backend.app.geospatial.study_area import load_scenario


def acquire_approved_lipas(settings):
 import requests
 service=DatasetService(settings); scenario=load_scenario(service.resolve_path('data/scenarios/hannes_2025.json'))
 # Approval applies to this exact existing Pirkkala scope only.
 if (scenario.study_area.centre_longitude,scenario.study_area.centre_latitude,scenario.study_area.radius_metres)!=(23.645,61.465,1000):
  raise ValueError('The approved 1.5 km Pirkkala acquisition scope differs; obtain fresh approval')
 params={'closeToLon':23.645,'closeToLat':61.465,'closeToDistanceKm':1.5,
  'fields':'name,type.name,type.typeCode,lastModified,owner,location.coordinates.wgs84','lang':'en','pageSize':100,'page':1}
 root=service.resolve_path('data/raw/facilities/lipas'); root.mkdir(parents=True,exist_ok=True)
 total=0; paths=[]
 for page in range(1,6):
  params['page']=page; dest=root/f'pirkkala_1500m_page_{page}.json'; sidecar=dest.with_suffix('.source.json')
  expected=requests.Request('GET','https://api.lipas.fi/v1/sports-places',params=params).prepare().url
  if dest.exists():
   meta=json.loads(sidecar.read_text())
   if sha256(dest)!=meta['sha256'] or meta['url']!=expected: raise ValueError('Cached public source mismatch')
   total+=dest.stat().st_size
  else:
   with requests.get('https://api.lipas.fi/v1/sports-places',params=params,stream=True,timeout=(10,25)) as response:
    response.raise_for_status(); chunks=[]
    for chunk in response.iter_content(65536):
     total+=len(chunk)
     if total>2*1024*1024: raise ValueError('Approved 2 MB limit exceeded')
     chunks.append(chunk)
    data=b''.join(chunks); json.loads(data)
    meta={'url':response.url,'retrieved_at':datetime.now(timezone.utc).isoformat(),
     'sha256':__import__('hashlib').sha256(data).hexdigest(),'status_code':response.status_code,
     'total_count':response.headers.get('X-total-count'),'link':response.headers.get('Link'),
     'provider':'University of Jyväskylä / LIPAS','license':'CC BY 4.0',
     'approved_scope':'Public listing within 1.5 km, maximum 2 MB, no emergency status inference'}
    # Never overwrite original bytes; a partial download is not published.
    import tempfile
    from pathlib import Path
    with tempfile.NamedTemporaryFile(dir=root,delete=False) as handle: handle.write(data); temporary=Path(handle.name)
    temporary.rename(dest); atomic_json(sidecar,meta)
  if total>2*1024*1024: raise ValueError('Cached approved scope exceeds byte budget')
  paths.append(dest.relative_to(service.root).as_posix())
  if meta['status_code']!=206 or not meta.get('link') or 'rel="next"' not in meta['link']: return paths
 raise ValueError('Approved small query pagination budget exceeded')


def main():
 p=argparse.ArgumentParser(description=__doc__); p.add_argument('--approved-lipas-query',action='store_true',required=True)
 p.parse_args(); print(json.dumps({'raw_paths':acquire_approved_lipas(get_settings())},indent=2))


if __name__=='__main__': main()
