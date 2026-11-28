"""Local CAP-style JSON exercise preview; intentionally no transport or delivery client."""
import json
from backend.app.schemas.safehaven import AlertPreview,AlertPreviewRequest,LIMITATIONS
from backend.app.services.dataset_service import DatasetService
from backend.app.services.preparedness_service import read_content,read_review
from backend.app.services.simulation_service import read_simulation
from backend.app.ai.preparedness_rules import digest
from backend.app.services.preprocessing_service import atomic_json
from backend.app.geospatial.raster_io import sha256


def preview_alert(settings,request):
 request=AlertPreviewRequest.model_validate(request.model_dump() if isinstance(request,AlertPreviewRequest) else request)
 service=DatasetService(settings); plan,evidence=read_content(service,request.plan_id)
 simulation=read_simulation(service,request.simulation_id)
 if plan.simulation_id!=request.simulation_id or plan.scenario_id!=simulation['request']['scenario_id']:
  raise ValueError('Preparedness plan and simulation identities differ')
 review=read_review(service,request.plan_id)
 content={'scenario_id':plan.scenario_id,'simulation_id':plan.simulation_id,'plan_id':plan.plan_id,
  'observed_weather_timestamp':simulation['exposure_context']['weather']['timestamp_utc'],
  'description':'EXERCISE PREVIEW ONLY. '+plan.situation_summary+' This is not an official warning, evacuation instruction or statement of facility availability.',
  'evidence_ids':[r.evidence_id for r in evidence.records],'review_status':review.status,
  'limitations':LIMITATIONS+['CAP-style JSON subset only; no full CAP validation, EWSS compatibility, authority approval or message delivery is implemented.']}
 preview=AlertPreview(preview_id=digest('preview',{'version':'1.0.0',**content}),**content)
 parent=service.resolve_path('data/results/safehaven/alerts/'+preview.preview_id)
 if parent.exists():
  manifest=json.loads((parent/'artifacts.json').read_text())
  if sha256(parent/'preview.json')!=manifest['sha256_checksum'] or AlertPreview.model_validate_json((parent/'preview.json').read_text())!=preview:
   raise ValueError('Exercise preview integrity mismatch')
 else:
  import tempfile
  parent.parent.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(dir=parent.parent,prefix='.preview-') as tmp:
   from pathlib import Path
   stage=Path(tmp)/'complete'; stage.mkdir()
   atomic_json(stage/'preview.json',preview.model_dump(mode='json'))
   atomic_json(stage/'artifacts.json',{'sha256_checksum':sha256(stage/'preview.json'),'transmitted':False})
   try: stage.rename(parent)
   except OSError:
    if not parent.exists(): raise
    if AlertPreview.model_validate_json((parent/'preview.json').read_text())!=preview: raise ValueError('Concurrent preview differs')
 return preview
