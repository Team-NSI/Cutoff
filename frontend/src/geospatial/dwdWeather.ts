/** Public DWD forecast imagery. Never an input to the historical backend assessment. */
export const DWD_WMS = 'https://maps.dwd.de/geoserver/ows';
export const DWD_LAYER = 'dwd:Aicon_reg025_fd_sl_T';
export const DWD_STYLE = 'aicon_reg025_fd_sl_t2m_wmc_isoarea';
export const DWD_LEGEND = `${DWD_WMS}?service=WMS&version=1.3.0&request=GetLegendGraphic&format=image%2Fpng&layer=${encodeURIComponent(DWD_LAYER)}`;
export interface WeatherProduct { run: string; times: string[]; initialTime: string }
const utc = (value: string) => /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{3})?Z$/.test(value) && Number.isFinite(Date.parse(value));

export function forecastProduct(run: string, advertisedRuns: string, extent: string): WeatherProduct {
  if (!utc(run) || !advertisedRuns.split(',').map(value => value.trim()).includes(run)) throw Error('Unverified forecast run');
  const parts = extent.trim().split('/');
  let values: string[];
  if (parts.length === 3) {
    if (!utc(parts[0]) || !utc(parts[1])) throw Error('Unverified forecast times');
    const step = /^PT(\d+)H$/.exec(parts[2]);
    if (!step || Number(step[1]) < 1 || Number(step[1]) > 24) throw Error('Unsupported forecast interval');
    const stride = Number(step[1]) * 3600000, start = Date.parse(parts[0]), end = Date.parse(parts[1]);
    if (end < start || (end - start) / stride > 160) throw Error('Unbounded forecast period');
    values = Array.from({ length: Math.floor((end - start) / stride) + 1 }, (_, i) => new Date(start + i * stride).toISOString());
  } else {
    values = extent.split(',').map(value => value.trim());
    if (values.length > 161 || !values.every(utc)) throw Error('Unverified forecast times');
  }
  const times = [...new Set(values.filter(value => Date.parse(value) > Date.parse(run)))].sort((a, b) => Date.parse(a) - Date.parse(b));
  if (!times.length) throw Error('No advertised forecast time');
  // AICON advertises analysis times too; start at a forecast lead with verified imagery.
  return { run, times, initialTime: times.find(time => Date.parse(time) >= Date.parse(run) + 12 * 3600000) ?? times[0] };
}

export async function loadWeatherProduct(signal: AbortSignal): Promise<WeatherProduct> {
  const response = await fetch(`${DWD_WMS}?service=WMS&version=1.3.0&request=GetCapabilities`, { signal });
  if (!response.ok) throw Error('Weather catalogue unavailable');
  const xml = new DOMParser().parseFromString(await response.text(), 'application/xml');
  const layer = [...xml.getElementsByTagNameNS('*', 'Layer')].find(layer => [...layer.children].some(child => child.localName === 'Name' && child.textContent === DWD_LAYER));
  if (!layer || xml.getElementsByTagName('parsererror').length) throw Error('Unsupported weather catalogue');
  const dimension = (name: string) => [...layer.children].find(child => child.localName === 'Dimension' && child.getAttribute('name')?.toLowerCase() === name.toLowerCase());
  const reference = dimension('REFERENCE_TIME'), time = dimension('time');
  const styles = [...layer.getElementsByTagNameNS('*', 'Style')];
  if (!styles.some(style => [...style.children].some(child => child.localName === 'Name' && child.textContent === DWD_STYLE))) throw Error('Weather legend unavailable');
  return forecastProduct(reference?.getAttribute('default') ?? '', reference?.textContent ?? '', time?.textContent ?? '');
}

export function weatherImageUrl(product: WeatherProduct, time: string) {
  if (!product.times.includes(time) || !utc(product.run)) throw Error('Time is not advertised by DWD');
  return `${DWD_WMS}?${new URLSearchParams({ service: 'WMS', version: '1.1.1', request: 'GetMap', layers: DWD_LAYER, styles: DWD_STYLE, srs: 'EPSG:4326', bbox: '-180,-90,180,90', width: '1440', height: '720', format: 'image/png', transparent: 'true', elevation: '2', time, DIM_REFERENCE_TIME: product.run })}`;
}
