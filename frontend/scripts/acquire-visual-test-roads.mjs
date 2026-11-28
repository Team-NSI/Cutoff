// One-time allowlisted research; never used by application search.
// https://operations.osmfoundation.org/policies/nominatim/ : one machine/thread,
// at most one lookup/second, cached originals, attribution, no retries.
import fs from 'node:fs/promises';
import crypto from 'node:crypto';
const destination = new URL('../src/dev/fixtures/', import.meta.url);
const names = ['Helsinki', 'Espoo', 'Rovaniemi'];
const municipalities = JSON.parse(await fs.readFile(new URL('../public/navigation/municipalities.json', import.meta.url), 'utf8')).municipalities;
const headers = { Accept: 'application/json', 'User-Agent': 'CutOff-Rehearse-visual-tests (https://github.com/Team-NSI/Cutoff)' };
await fs.mkdir(destination, { recursive: true });
const exists = async file => { try { await fs.access(file); return true; } catch { return false; } };
const entries = [];
for (const name of names) {
  const municipality = municipalities.find(m => m.name === name), key = name.toLowerCase();
  const locationUrl = `https://nominatim.openstreetmap.org/search?${new URLSearchParams({ city: name, country: 'Finland', format: 'jsonv2', limit: '1' })}`;
  const locationFile = new URL(`${key}-location-source.json`, destination);
  let location;
  if (name === 'Helsinki') {
    // Already verified during this task. Do not repeat the same geocoding lookup.
    location = { name: 'Helsinki', lat: '60.1666204', lon: '24.9435408', osm_type: 'relation', osm_id: 34914 };
  } else {
    if (!await exists(locationFile)) {
      await new Promise(resolve => setTimeout(resolve, 1100));
      const response = await fetch(locationUrl, { headers, signal: AbortSignal.timeout(15000) });
      if (!response.ok) throw Error(`Location lookup failed: HTTP ${response.status}; no retry`);
      await fs.writeFile(locationFile, Buffer.from(await response.arrayBuffer()), { flag: 'wx' });
    }
    location = JSON.parse(await fs.readFile(locationFile, 'utf8'))[0];
  }
  const lon = Number(location?.lon), lat = Number(location?.lat);
  if (!municipality || !Number.isFinite(lon) || !Number.isFinite(lat) || lon < 19 || lon > 32 || lat < 59 || lat > 71) throw Error('Finnish location could not be verified');
  const half = name === 'Helsinki' ? .003 : .0015;
  const bbox = [lon - half, lat - half, lon + half, lat + half].map(n => Number(n.toFixed(7)));
  const sourceUrl = `https://api.openstreetmap.org/api/0.6/map.json?bbox=${bbox.join(',')}`;
  const file = `${key}-map-source.json`, target = new URL(file, destination);
  let retrievedAt = null;
  if (!await exists(target)) {
    const response = await fetch(sourceUrl, { headers, signal: AbortSignal.timeout(20000) });
    if (!response.ok) throw Error(`Road sample failed: HTTP ${response.status}; no retry`);
    const bytes = Buffer.from(await response.arrayBuffer());
    if (bytes.length > 5000000) throw Error('Source exceeds the 5 MB cache limit');
    await fs.writeFile(target, bytes, { flag: 'wx' }); retrievedAt = new Date().toISOString();
  }
  const bytes = await fs.readFile(target), source = JSON.parse(bytes.toString('utf8'));
  if (!Array.isArray(source.elements) || source.elements.length > 30000 || !source.elements.some(e => e.type === 'way' && e.tags?.highway)) throw Error('No validated road geometry was returned');
  entries.push({ municipality: name, municipalityId: municipality.id, file, sourceUrl, requestBbox: bbox, requestedCentre: [lon, lat], locationSourceUrl: locationUrl, locationCache: name === 'Helsinki' ? null : `${key}-location-source.json`, locationEvidence: name === 'Helsinki' ? 'Verified provider response excerpt recorded during this task; not a full cached response' : 'Original cached provider response', retrievedAt, retrievalDate: retrievedAt?.slice(0, 10) ?? '2026-11-28', providerSnapshotUtc: null, sha256: crypto.createHash('sha256').update(bytes).digest('hex'), crs: 'EPSG:4326', units: 'degrees', license: 'ODbL-1.0', licenseUrl: 'https://opendatacommons.org/licenses/odbl/1-0/', attribution: '© OpenStreetMap contributors', elementCount: source.elements.length, limitations: ['Small bounded contemporary extract, not a complete municipal network or historical Hannes evidence.', 'Returned ways can extend outside the request box.', 'Only up to 16 named road ways are used in visual tests; source coordinates are unchanged.', 'No actual vulnerability, temperature, road availability or historical damage is inferred.'] });
  console.log(`${name}: cached ${source.elements.length} real source elements; ${bytes.length} bytes.`);
}
const manifest = new URL('roads-provenance.json', destination);
if (await exists(manifest)) throw Error('Existing provenance will not be overwritten');
await fs.writeFile(manifest, JSON.stringify({ purpose: 'Isolated development visual tests, not backend application datasets', provider: 'OpenStreetMap', entries }, null, 2) + '\n', { flag: 'wx' });
