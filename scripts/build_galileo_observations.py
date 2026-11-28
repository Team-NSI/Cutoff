"""Offline-only processing of the two explicitly supplied FINPOS ZIP files."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from backend.app.config import Settings
from backend.app.geospatial.galileo_navigation import archive_navigation,parse_rinex,analyse,iso,LIMITATIONS
from backend.app.schemas.dataset import Dataset,ValidationReport
from backend.app.services.dataset_service import DatasetService
from backend.app.services.galileo_analysis_service import code_hashes,REPORT_ID

SOURCES={'historical':('CutOff_Galileo_Hannes_2025.zip','2025-12-27T20:00:00+00:00','2025-12-27T23:00:00+00:00'),
         'recent':('CutOff_Galileo_2026.zip','2026-11-27T10:00:00+00:00','2026-11-27T11:00:00+00:00')}
TERMS='https://www.maanmittauslaitos.fi/en/finpos/kayttoehdot'


def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def write_once(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():
        if path.read_bytes()!=data:raise ValueError('Refusing to replace existing Galileo artifact')
    else:path.write_bytes(data)


def plot(analysis,output):
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import pyplot as plt
    times=[datetime.fromisoformat(e['timestamp_utc'].replace('Z','+00:00')) for e in analysis['epochs']]
    chosen=next((e for e in analysis['epochs'] if e['geometry']),analysis['epochs'][0])
    output.mkdir(parents=True,exist_ok=True)
    for kind in ['skyplot','visibility','dop']:
        fig=plt.figure(figsize=(9,5.5))
        ax=fig.add_subplot(111,projection='polar' if kind=='skyplot' else None)
        if kind=='skyplot':
            import math
            ax.set_theta_zero_location('N');ax.set_theta_direction(-1);ax.set_ylim(0,90)
            ax.set_yticks([0,30,60,80]);ax.set_yticklabels(['90°','60°','30°','10°'])
            for s in chosen['satellites']:
                if s['elevation_deg']>=0:
                    theta=math.radians(s['azimuth_deg']);radius=90-s['elevation_deg']
                    ax.scatter(theta,radius,color='#176c7c' if s['predicted_visible'] else '#aaaaaa')
                    ax.annotate(s['satellite_id'],(theta,radius),fontsize=8)
            ax.set_title('Predicted Galileo sky · '+chosen['timestamp_utc'],pad=25)
        elif kind=='visibility':
            ax.plot(times,[e['visible_satellites'] for e in analysis['epochs']],label='Eligible above 10° mask')
            ax.axhline(4,color='grey',linestyle='--',label='Four satellites (not a measured fix)');ax.set_ylabel('Predicted satellite count');ax.legend()
        else:
            for name in ['PDOP','HDOP','VDOP','GDOP','TDOP']:
                ax.plot(times,[e['geometry'][name] if e['geometry'] else float('nan') for e in analysis['epochs']],label=name)
            ax.set_ylabel('Dimensionless geometry');ax.legend()
        if kind!='skyplot':ax.set_xlabel('UTC');fig.autofmt_xdate()
        fig.text(.5,.015,'Modelled broadcast-ephemeris geometry · not receiver observations or measured accuracy',ha='center',fontsize=8)
        fig.tight_layout(rect=(0,.04,1,.97));fig.savefig(output/(kind+'.png'),dpi=120);plt.close(fig)


def build(settings=None):
    settings=settings or Settings(_env_file=None);root=settings.project_root;service=DatasetService(settings)
    area=json.loads((root/'data/scenarios/hannes_2025.json').read_text())['study_area']
    observer={'longitude':area['centre_longitude'],'latitude':area['centre_latitude'],'ellipsoidal_height_m':0,
              'reference_frame':'WGS84 / EPSG:4979; GTRF approximated; no epoch-dependent transformation'}
    datasets=[];analyses={};source_paths=[]
    for key,(filename,start,end) in SOURCES.items():
        path=root/'data/raw/galileo/finpos'/filename
        raw,members,member=archive_navigation(path);records=parse_rinex(raw)
        extracted=root/'data/raw/galileo/finpos/extracted'/key/Path(member).name
        write_once(extracted,raw);source_paths.extend([path,extracted])
        unique={json.dumps(r,sort_keys=True) for r in records}
        datasets.append({'dataset_id':key,'provider':'National Land Survey of Finland / FINPOS',
          'source_url':'https://finpos.nls.fi/','acquisition_method':'User-supplied manual download; provider origin asserted by user, not cryptographically authenticated',
          'retrieval_timestamp':None,'license':None,'terms_url':TERMS,
          'redistribution_status':'Not established from supplied ZIPs; confirm FINPOS data reuse terms before external distribution',
          'archive_path':str(path.relative_to(root)),'archive_sha256':digest(path),'archive_size_bytes':path.stat().st_size,
          'members':members,'navigation_member':member,'navigation_path':str(extracted.relative_to(root)),
          'navigation_sha256':digest(extracted),'navigation_size_bytes':len(raw),'rinex_version':'3.05','constellation':'Galileo',
          'record_count':len(records),'exact_duplicate_count':len(records)-len(unique),
          'satellite_ids':sorted({r['satellite_id'] for r in records}),
          'record_start_gst':min(r['toc_gst'] for r in records),'record_end_gst':max(r['toc_gst'] for r in records),
          'clock_parameters_present':True,'iodnav_values':sorted({int(r['orbit'][0]) for r in records}),
          'data_source_counts':dict(Counter(str(int(r['orbit'][17])) for r in records)),
          'health_counts':dict(Counter(str(int(r['orbit'][21])) for r in records)),
          'transmission_time_note':'Supplied records contain zero transmission-time fields inconsistent with this daytime extract; not used as reception evidence',
          'receiver_observations_available':False})
        analyses[key]=analyse(records,datetime.fromisoformat(start),datetime.fromisoformat(end),observer)
    identity={'sources':{str(p.relative_to(root)):digest(p) for p in source_paths},'observer':observer,'code':code_hashes(),'periods':SOURCES}
    run_id=hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest()[:24]
    folder=root/'data/processed/galileo'/run_id;results=root/'data/results/galileo'/run_id
    report_path=folder/'report.json'
    if report_path.exists():
        from backend.app.services.galileo_analysis_service import report
        return report(settings)
    previews=[]
    for key,analysis in analyses.items():
        plot(analysis,results/key)
        for name in ['skyplot','visibility','dop']:
            previews.append({'dataset_id':key,'name':name+'.png','url':f'/api/v1/galileo/previews/{key}/{name}.png'})
    artifact_paths=source_paths+sorted(results.rglob('*.png'))
    hashes={str(p.relative_to(root)):digest(p) for p in artifact_paths}
    value={'run_id':run_id,'observer':observer,'datasets':datasets,'analyses':analyses,'previews':previews,
           'artifact_hashes':hashes,'code_hashes':code_hashes(),'limitations':LIMITATIONS,
           'numerical_validation':'Analytic unit fixtures, independent scipy Kepler root checks and pyproj observer checks only; no trusted independent full-orbit validation'}
    write_once(report_path,(json.dumps(value,indent=2,allow_nan=False)+'\n').encode())
    # Single sequential registry writer; earlier entries remain substantively untouched.
    for path in artifact_paths+[report_path]:
        rel=str(path.relative_to(root));is_report=path==report_path
        ident=REPORT_ID if is_report else 'galileo_'+hashlib.sha256(rel.encode()).hexdigest()[:20]
        entry=Dataset(dataset_id=ident,name='FINPOS Galileo '+('analysis report' if is_report else path.name),
          provider='National Land Survey of Finland / FINPOS',source_url='https://finpos.nls.fi/',
          acquisition_method='Approved offline local ingestion; no new download',local_path=rel,
          file_format=path.suffix.lstrip('.'),data_category='real',status='validated',
          representation='derived' if is_report or path.suffix=='.png' else 'source',
          license=None,attribution='Source: National Land Survey of Finland / FINPOS; derived modelled geometry by CutOff Rehearse',
          limitations=LIMITATIONS+['Redistribution permission not established; confirm FINPOS terms before transferring these data'],
          provenance={'terms_url':TERMS,'run_id':run_id,'code_hashes':code_hashes(),'source_hashes':identity['sources']},
          validation=ValidationReport(valid=True,checked_at=datetime.now(timezone.utc),kind='galileo_local_navigation_or_derived_artifact',errors=[]),
          file_size_bytes=path.stat().st_size,file_mtime_ns=path.stat().st_mtime_ns,sha256_checksum=digest(path))
        service.register(entry)
    return value


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    value=build();print(json.dumps({'run_id':value['run_id'],'datasets':value['datasets'],
                                   'summaries':{k:v['summary'] for k,v in value['analyses'].items()}},indent=2,allow_nan=False))

if __name__=='__main__':main()
