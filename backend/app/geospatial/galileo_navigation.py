"""Bounded RINEX 3.05 Galileo E1 geometry; no receiver solution or authentication.

RINEX A8 uses continuous GPS-aligned weeks, not the transmitted GST week.
Orbit equations follow Galileo OS SIS ICD 2.2 Table 68. See GALILEO_OBSERVATIONS.
"""
from datetime import datetime, timedelta, timezone
from pathlib import PurePosixPath
import math
import re
import stat
import zipfile

import numpy as np
from pyproj import Transformer

UTC = timezone.utc
GPS_EPOCH = datetime(1980, 1, 6, tzinfo=UTC)
MU = 3.986004418e14
OMEGA_E = 7.2921151467e-5
MAX_AGE = 14400
LABEL = 'Modelled Galileo satellite geometry from broadcast ephemerides.'
LIMITATIONS = [
    LABEL,
    'No receiver observations, received signal measurements, receiver position fix or measured accuracy are available.',
    'DOP is dimensionless, unweighted geometry, not positioning error in metres or a guarantee of a fix.',
    'No independent trusted orbit implementation or precise-orbit comparison has validated these results; exploratory engineering analysis only.',
    'No OSNMA authentication, live citizen positioning or EWSS reception/transmission is implemented.',
    'Observer is the configured Pirkkala centre at assumed zero ellipsoidal height; GTRF satellite coordinates are approximated in WGS84 without epoch-dependent frame transformation.',
    'Receive-epoch geometric positions omit signal-flight-time/Earth-rotation propagation, atmospheric effects, terrain/building masks and receiver errors.',
    'GST is approximated by GPS time; UTC conversion uses 18 seconds for these 2025/2026 dates, without broadcast sub-microsecond GST-UTC corrections.',
    'Record clock epochs are not reception timestamps. This is retrospective geometry, not proof that messages were available to a receiver at that instant.',
]


def iso(t):
    return t.isoformat().replace('+00:00', 'Z')


def utc_seconds(t):
    if t.tzinfo is None or not 2025 <= t.astimezone(UTC).year <= 2026:
        raise ValueError('Only aware 2025/2026 dates with the documented UTC offset are supported')
    return (t.astimezone(UTC) - GPS_EPOCH).total_seconds() + 18


def archive_navigation(path):
    """Validate all ZIP members; return only the genuine Galileo nav member in memory."""
    with zipfile.ZipFile(path) as z:
        infos = z.infolist()
        if len(infos) > 50 or sum(i.file_size for i in infos) > 20_000_000:
            raise ValueError('Archive exceeds bounded source limits')
        names = []
        for i in infos:
            name = i.filename.replace('\\', '/')
            p = PurePosixPath(name)
            if p.is_absolute() or '..' in p.parts or ':' in name or stat.S_ISLNK(i.external_attr >> 16):
                raise ValueError('Unsafe ZIP member')
            if name in names:
                raise ValueError('Duplicate ZIP member')
            names.append(name)
        if z.testzip() is not None:
            raise ValueError('ZIP integrity failure')
        selected = [i for i in infos if re.search(r'\.\d{2}l$', i.filename)]
        if len(selected) != 1:
            raise ValueError('Expected exactly one Galileo navigation file')
        return z.read(selected[0]), names, selected[0].filename.replace('\\', '/')


def parse_rinex(raw):
    lines = raw.decode('ascii').splitlines()
    if not lines or lines[0][:9].strip() != '3.05' or lines[0][20:21] != 'N' or lines[0][40:41] != 'E':
        raise ValueError('Expected RINEX 3.05 Galileo navigation data')
    end = next((i for i, line in enumerate(lines) if line[60:].strip() == 'END OF HEADER'), None)
    if end is None:
        raise ValueError('Missing RINEX header terminator')
    data = [line for line in lines[end+1:] if line.strip()]
    if len(data) % 8:
        raise ValueError('Truncated Galileo record')
    records = []
    for offset in range(0, len(data), 8):
        group = data[offset:offset+8]
        if not re.fullmatch(r'E\d{2}', group[0][:3]) or not 1 <= int(group[0][1:3]) <= 36:
            raise ValueError('Unsupported constellation or satellite identifier')
        fields = group[0][4:23].split()
        toc = datetime(*map(int, fields), tzinfo=UTC)  # GST calendar, deliberately NOT labelled UTC
        clock = [float(group[0][23+19*j:42+19*j].replace('D', 'E')) for j in range(3)]
        values = []
        for line in group[1:]:
            for j in range(4):
                field = line[4+19*j:23+19*j].strip()
                values.append(float(field.replace('D', 'E')) if field else None)
        required = [*values[:19], *values[20:24], *clock]
        if any(v is None or not math.isfinite(v) for v in required):
            raise ValueError('Missing/nonfinite required navigation field')
        for i in [0, 17, 18, 21]:
            if values[i] != int(values[i]):
                raise ValueError('Noninteger navigation status/week/issue field')
        if not 0 <= values[0] <= 1023 or not 0 <= values[5] < 1 or values[7] <= 0 or not 0 <= values[8] < 604800 or not 0 <= values[21] <= 511:
            raise ValueError('Invalid orbital/status fields')
        toc_seconds = (toc - GPS_EPOCH).total_seconds()
        toe_seconds = values[18]*604800 + values[8]
        # No silent week repair: A8 requires a full, GPS-aligned continuous week.
        if abs(toc_seconds-toe_seconds) > MAX_AGE:
            raise ValueError('Ambiguous/wrong week or inconsistent toe/toc')
        records.append({'satellite_id':group[0][:3], 'toc_gst':toc.isoformat().removesuffix('+00:00'),
                        'toc_seconds':toc_seconds, 'toe_seconds':toe_seconds,
                        'clock':clock, 'orbit':values})
    if not records:
        raise ValueError('No Galileo records')
    return records


def eligible(record):
    p = record['orbit']; source = int(p[17]); health = int(p[21])
    # E1 health is only valid for I/NAV (bits 0 or 2); never interpret F/NAV's zero placeholders.
    return bool(source & 5) and not bool(source & 2) and (source & 768) == 512 and (health & 7) == 0 and p[20] >= 0


def select_records(records, seconds):
    """Latest non-future batch first, then health; never fall back past a newer unhealthy batch."""
    latest = {}
    for r in records:
        if 0 <= seconds-r['toc_seconds'] <= MAX_AGE and 0 <= seconds-r['toe_seconds'] <= MAX_AGE:
            sid=r['satellite_id']
            key=(r['toc_seconds'],r['toe_seconds'])
            if sid not in latest or key > (latest[sid]['toc_seconds'],latest[sid]['toe_seconds']):
                latest[sid]=r
            elif key == (latest[sid]['toc_seconds'],latest[sid]['toe_seconds']) and r != latest[sid]:
                # Conflicting duplicates are conservatively unusable, regardless of file order.
                latest[sid]={**latest[sid], 'conflicting_duplicate':True}
    return [r for _,r in sorted(latest.items()) if eligible(r) and not r.get('conflicting_duplicate')]


def satellite_ecef(record, seconds):
    p = record['orbit']; tk = seconds-record['toe_seconds']
    if not 0 <= tk <= MAX_AGE:
        raise ValueError('Outside bounded ephemeris validity')
    a=p[7]**2; eccentricity=p[5]
    mean=(p[3]+(math.sqrt(MU/a**3)+p[2])*tk+math.pi)%(2*math.pi)-math.pi
    anomaly=mean
    for _ in range(30):
        step=(anomaly-eccentricity*math.sin(anomaly)-mean)/(1-eccentricity*math.cos(anomaly))
        anomaly-=step
        if abs(step)<1e-13:
            break
    else:
        raise ValueError('Kepler iteration failed')
    v=math.atan2(math.sqrt(1-eccentricity**2)*math.sin(anomaly), math.cos(anomaly)-eccentricity)
    phi=v+p[14]; c=math.cos(2*phi); s=math.sin(2*phi)
    u=phi+p[6]*s+p[4]*c
    radius=a*(1-eccentricity*math.cos(anomaly))+p[1]*s+p[13]*c
    inc=p[12]+p[16]*tk+p[11]*s+p[9]*c
    node=p[10]+(p[15]-OMEGA_E)*tk-OMEGA_E*p[8]
    x=radius*math.cos(u);y=radius*math.sin(u)
    return np.array([x*math.cos(node)-y*math.cos(inc)*math.sin(node),
                     x*math.sin(node)+y*math.cos(inc)*math.cos(node),y*math.sin(inc)])


def topocentric(position, longitude, latitude, height=0):
    observer=np.array(Transformer.from_crs(4979,4978,always_xy=True).transform(longitude,latitude,height))
    lon,lat=map(math.radians,[longitude,latitude]);delta=position-observer
    rotation=np.array([[-math.sin(lon),math.cos(lon),0],
                       [-math.sin(lat)*math.cos(lon),-math.sin(lat)*math.sin(lon),math.cos(lat)],
                       [math.cos(lat)*math.cos(lon),math.cos(lat)*math.sin(lon),math.sin(lat)]])
    enu=rotation@delta;distance=float(np.linalg.norm(enu))
    if not distance>0:raise ValueError('Zero geometric range')
    return {'azimuth_deg':math.degrees(math.atan2(enu[0],enu[1]))%360,
            'elevation_deg':math.degrees(math.atan2(enu[2],math.hypot(enu[0],enu[1]))),
            'geometric_range_m':distance},enu/distance


def geometry_dop(unit_enu):
    if len(unit_enu)<4:return None
    h=np.column_stack([-np.asarray(unit_enu),np.ones(len(unit_enu))])
    if np.linalg.matrix_rank(h)<4 or np.linalg.cond(h)>1e6:return None
    q=np.linalg.inv(h.T@h);d=np.diag(q)
    if np.any(d<0) or not np.isfinite(d).all():return None
    return {'GDOP':float(np.sqrt(d.sum())),'PDOP':float(np.sqrt(d[:3].sum())),
            'HDOP':float(np.sqrt(d[:2].sum())),'VDOP':float(np.sqrt(d[2])),'TDOP':float(np.sqrt(d[3]))}


def analyse(records, start, end, observer, mask=10, step=60):
    if not 0<=mask<90 or not 1<=step<=3600 or end<start or (end-start).total_seconds()>86400:
        raise ValueError('Invalid bounded analysis request')
    epochs=[];t=start
    while t<=end:
        selected=select_records(records,utc_seconds(t));satellites=[];units=[]
        for r in selected:
            position=satellite_ecef(r,utc_seconds(t))
            angles,unit=topocentric(position,observer['longitude'],observer['latitude'],observer['ellipsoidal_height_m'])
            visible=angles['elevation_deg']>=mask
            if visible:units.append(unit)
            satellites.append({'satellite_id':r['satellite_id'],**angles,'predicted_visible':visible,
                               'ecef_m':position.tolist(),'iodnav':int(r['orbit'][0]),
                               'ephemeris_age_seconds':utc_seconds(t)-r['toe_seconds'],
                               'data_source_bits':int(r['orbit'][17]),'health_bits':int(r['orbit'][21])})
        epochs.append({'timestamp_utc':iso(t),'eligible_satellites':len(selected),'visible_satellites':len(units),
                       'geometry':geometry_dop(units),'satellites':satellites})
        t+=timedelta(seconds=step)
    def stats(values):
        return {'minimum':min(values),'maximum':max(values),'mean':float(np.mean(values))} if values else None
    summary={'analysed_epoch_count':len(epochs),'unavailable_epoch_count':sum(e['eligible_satellites']==0 for e in epochs),
             'geometry_unavailable_epoch_count':sum(e['geometry'] is None for e in epochs),
             'at_least_four_visible_percent':100*sum(e['visible_satellites']>=4 for e in epochs)/len(epochs),
             'predicted_visible_satellites':stats([e['visible_satellites'] for e in epochs]),
             'PDOP':stats([e['geometry']['PDOP'] for e in epochs if e['geometry']]),
             'HDOP':stats([e['geometry']['HDOP'] for e in epochs if e['geometry']])}
    return {'label':LABEL,'observer':observer,'elevation_mask_deg':mask,'step_seconds':step,
            'start_utc':iso(start),'end_utc':iso(end),'summary':summary,'epochs':epochs,'limitations':LIMITATIONS}
