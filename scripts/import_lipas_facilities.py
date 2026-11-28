"""Normalize an already approved raw LIPAS response; never downloads facility records."""
from datetime import datetime,timezone
import argparse
import hashlib
import json
from pathlib import Path
from backend.app.config import get_settings
from backend.app.schemas.safehaven import Facility,FacilityCatalog,FactEvidence
from backend.app.schemas.dataset import Dataset,ValidationReport
from backend.app.services.dataset_service import DatasetService
from backend.app.services.preprocessing_service import atomic_json
from backend.app.geospatial.raster_io import sha256
from backend.app.geospatial.road_preprocessing import stable_id
from backend.app.services.safehaven_service import build_facility_outputs

PUBLISHED_INDOOR_TYPES={'Gym','Gymnastics hall','Competition ice arena'}


def normalize_records(records,meta):
 checked=datetime.fromisoformat(meta['retrieved_at'])
 facilities=[]; excluded=[]
 for record in records:
  identity=str(record['sportsPlaceId'])
  if record.get('owner')!='Municipality' or record.get('type',{}).get('name') not in PUBLISHED_INDOOR_TYPES:
   excluded.append({'source_id':identity,'reason':'Not a municipally owned indoor type selected for this public-building assessment'})
   continue
  coords=record.get('location',{}).get('coordinates',{}).get('wgs84')
  if coords is None:
   excluded.append({'source_id':identity,'reason':'Published WGS84 location missing; no coordinates invented'})
   continue
  source='safehaven_facility_source'
  facilities.append(Facility(facility_id=stable_id('facility',[source,identity]),original_source_id=identity,
   name=record.get('name'),published_category=record['type']['name'],longitude=coords['lon'],latitude=coords['lat'],
   source_dataset_id=source,source_url=meta['url'],source_reference_timestamp=None,
   license='CC BY 4.0',attribution='LIPAS / University of Jyväskylä, CC BY 4.0',
   existence_evidence=FactEvidence(source_url=meta['url'],source_record_id=identity,checked_at=checked,
    statement='Public LIPAS record publishes facility identity/type/location and Municipality ownership; emergency status is not supplied.'),
   supporting_source_records=[{'source_id':identity,'source_type_code':record['type']['typeCode'],
    'published_owner':record['owner'],'last_modified_as_published':record.get('lastModified'),
    'last_modified_timezone':'unknown; not inferred','raw_response_sha256':meta['sha256']}]))
 return FacilityCatalog(facilities=sorted(facilities,key=lambda f:f.facility_id)),excluded


def import_source(settings,raw_relative):
 service=DatasetService(settings); raw=service.resolve_path(raw_relative); sidecar=raw.with_suffix('.source.json')
 meta=json.loads(sidecar.read_text())
 if sha256(raw)!=meta['sha256']: raise ValueError('Raw public response checksum mismatch')
 records=json.loads(raw.read_text()); catalog,excluded=normalize_records(records,meta)
 code=sha256(Path(__file__))
 generation=hashlib.sha256(json.dumps({'raw':meta['sha256'],'code':code,'types':sorted(PUBLISHED_INDOOR_TYPES)},sort_keys=True).encode()).hexdigest()[:24]
 folder=service.resolve_path('data/processed/facilities/sources/'+generation)
 if not folder.exists():
  import tempfile
  folder.parent.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(dir=folder.parent,prefix='.source-') as tmp:
   stage=Path(tmp)/'complete'; stage.mkdir()
   atomic_json(stage/'facilities.json',catalog.model_dump(mode='json'))
   atomic_json(stage/'selection.json',{'raw_records':len(records),'selected_records':len(catalog.facilities),
    'selected_published_types':sorted(PUBLISHED_INDOOR_TYPES),'owner_filter':'Municipality','excluded':excluded,
    'raw_sha256':meta['sha256'],'source_url':meta['url'],'parser_code_sha256':code})
   stage.rename(folder)
 now=datetime.now(timezone.utc); registry=service.load(); ids={'lipas_facility_raw','lipas_facility_request_metadata','safehaven_facility_source'}
 entries=[e for e in registry.datasets if e.dataset_id not in ids]
 for key,path,representation in [('lipas_facility_raw',raw,'source'),('lipas_facility_request_metadata',sidecar,'source'),('safehaven_facility_source',folder/'facilities.json','derived')]:
  existing=service.get(key)
  if existing and existing.local_path==path.relative_to(service.root).as_posix() and existing.sha256_checksum==sha256(path):
   entries.append(existing); continue
  entry=Dataset(dataset_id=key,name=key.replace('_',' ').capitalize(),provider='LIPAS / University of Jyväskylä',
   description='Public sports facility listings; no emergency designation/readiness/capacity inferred.',
   source_url=meta['url'],acquisition_method='User-approved bounded LIPAS GET; local conservative normalization',
   acquisition_timestamp=datetime.fromisoformat(meta['retrieved_at']),data_category='real',representation=representation,
   local_path=path.relative_to(service.root).as_posix(),file_format='json',status='validated',crs='EPSG:4326' if key=='safehaven_facility_source' else None,
   license='CC BY 4.0',attribution='LIPAS / University of Jyväskylä, CC BY 4.0',
   validation=ValidationReport(valid=True,checked_at=now,kind='public_facility_source',details={'raw_records':len(records),'selected_records':len(catalog.facilities),'source_checksum_verified':True}),
   provenance={'raw_sha256':meta['sha256'],'source_url':meta['url'],'source_reference_date':None,
    'selection_report':(folder/'selection.json').relative_to(service.root).as_posix(),'selection_generation':generation,
    'approval':'Explicit user approval in Phase 10 for 1.5 km query, maximum 2 MB',
    'missing_fields':['official_emergency_designation','current_opening','readiness','capacity','lastModified_timezone']},
   limitations=['Published public facility existence/type/location only; no emergency role or current availability.','Published lastModified lacks an offset and is preserved verbatim rather than assigned a timezone.'])
  entries.append(entry.model_copy(update=service.fingerprint(entry)))
 replacements={e.dataset_id:e for e in entries if e.dataset_id in ids}
 original_ids={e.dataset_id for e in registry.datasets}
 registry.datasets=[replacements.get(e.dataset_id,e) for e in registry.datasets]+[e for key,e in replacements.items() if key not in original_ids]
 # Preserve manifest bytes on unchanged imports.
 if registry.model_dump(mode='json')!=service.load().model_dump(mode='json'): service.save(registry)
 return {'raw_records':len(records),'selected_records':len(catalog.facilities),'source_generation':generation}


def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('raw_relative_path'); args=parser.parse_args(); settings=get_settings()
 source=import_source(settings,args.raw_relative_path)
 report,reused=build_facility_outputs(settings)
 print(json.dumps({'source':source,'reused':reused,'report':report},indent=2))


if __name__=='__main__': main()
