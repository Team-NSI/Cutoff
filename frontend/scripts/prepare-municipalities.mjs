import fs from 'node:fs';
import crypto from 'node:crypto';

// Navigation only: source geometry is never used for exposure or population analysis.
const sourcePath = new URL('../public/navigation/municipalities-2026-source.geojson', import.meta.url);
const bytes = fs.readFileSync(sourcePath);
const source = JSON.parse(bytes);
if (source.type !== 'FeatureCollection' || source.numberReturned !== source.features.length || source.numberMatched !== source.features.length) throw Error('Incomplete municipality source');
const municipalities = source.features.map(feature => {
  const p = feature.properties;
  const bounds = [Infinity, Infinity, -Infinity, -Infinity];
  const visit = coordinates => {
    if (typeof coordinates[0] === 'number') {
      const [x, y] = coordinates;
      if (!Number.isFinite(x) || !Number.isFinite(y) || x < 19 || x > 32 || y < 59 || y > 71) throw Error('Unexpected geographic coordinates');
      bounds[0] = Math.min(bounds[0], x); bounds[1] = Math.min(bounds[1], y);
      bounds[2] = Math.max(bounds[2], x); bounds[3] = Math.max(bounds[3], y);
    } else coordinates.forEach(visit);
  };
  visit(feature.geometry.coordinates);
  if (!/^\d{3}$/.test(p.kunta) || p.vuosi !== 2026 || typeof p.nimi !== 'string' || !bounds.every(Number.isFinite)) throw Error('Invalid municipal identity');
  return { id: p.kunta, name: p.nimi, swedishName: p.namn, bounds };
}).sort((a,b) => a.name.localeCompare(b.name, 'fi'));
if (new Set(municipalities.map(m => m.id)).size !== municipalities.length) throw Error('Duplicate municipality');
const metadataPath = new URL('../public/navigation/provenance.json', import.meta.url);
const metadata = fs.existsSync(metadataPath) ? JSON.parse(fs.readFileSync(metadataPath)) : {
  provider: 'Statistics Finland', license: 'CC-BY-4.0', referenceYear: 2026,
  sourceUrl: 'https://geo.stat.fi/geoserver/tilastointialueet/wfs?service=WFS&version=2.0.0&request=GetFeature&typeNames=tilastointialueet:kunta1000k_2026&outputFormat=application/json&srsName=CRS:84',
  retrievedAt: new Date().toISOString(),
  sourceSha256: crypto.createHash('sha256').update(bytes).digest('hex'),
  crs: 'OGC:CRS84', units: 'degrees', scale: '1:1000000',
  preprocessing: 'Preserve official Finnish/Swedish names and municipality codes. Calculate longitude/latitude envelopes from original coordinates for camera framing only.',
  limitations: ['Generalised statistical boundaries; not an analytical coverage layer.', 'Municipality navigation does not establish backend data or rehearsal availability.'],
};
if (metadata.sourceSha256 !== crypto.createHash('sha256').update(bytes).digest('hex')) throw Error('Source changed');
fs.writeFileSync(metadataPath, JSON.stringify(metadata, null, 2)+'\n');
fs.writeFileSync(new URL('../public/navigation/municipalities.json', import.meta.url), JSON.stringify({ ...metadata, municipalities })+'\n');
console.log(`Prepared ${municipalities.length} official municipal navigation extents`);
