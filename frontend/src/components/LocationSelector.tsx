import { useEffect, useId, useRef, useState } from 'react';
import { ChevronDown, Search, X } from 'lucide-react';
import { parseMunicipalities, searchMunicipalities, municipalScenarios, type Municipality, type Scenario } from '../api/analysis';

export default function LocationSelector({ selected, scenarios, onSelect, onPreview }: { selected: Municipality | null; scenarios: Scenario[]; onSelect: (m: Municipality | null) => void; onPreview?: (m: Municipality) => void }) {
  const [open, setOpen] = useState(false), [query, setQuery] = useState('');
  const [places, setPlaces] = useState<Municipality[]>([]), [state, setState] = useState<'loading' | 'ready' | 'unavailable'>('loading');
  const id = useId();
  const trigger = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    const controller = new AbortController();
    void fetch('/navigation/municipalities.json', { signal: AbortSignal.any([controller.signal, AbortSignal.timeout(8000)]) }).then(r => { if (!r.ok) throw Error(); return r.json(); }).then(value => { if (!controller.signal.aborted) { setPlaces(parseMunicipalities(value)); setState('ready'); } }).catch(() => { if (!controller.signal.aborted) setState('unavailable'); });
    return () => controller.abort();
  }, []);
  useEffect(() => {
    if (!open) return;
    const close = (e: KeyboardEvent) => { if (e.key === 'Escape') { setOpen(false); trigger.current?.focus(); } };
    document.addEventListener('keydown', close); return () => document.removeEventListener('keydown', close);
  }, [open]);
  const results = searchMunicipalities(places, query);
  const testCities = import.meta.env.DEV ? places.filter(place => ['Helsinki', 'Espoo', 'Rovaniemi'].includes(place.name) && `${place.name} test`.toLocaleLowerCase('fi').includes(query.trim().toLocaleLowerCase('fi'))) : [];
  const choose = (m: Municipality | null) => { onSelect(m); setOpen(false); setQuery(''); trigger.current?.focus(); };
  return <div className="location-selector">
    <button ref={trigger} className="region-button" aria-expanded={open} aria-controls={id} onClick={() => setOpen(!open)}><Search size={14} /><span>{selected?.name ?? 'Choose municipality'}</span><ChevronDown size={12} /></button>
    {open && <section className="location-menu panel" id={id} aria-label="Choose a city or municipality">
      <div className="panel-heading"><h2>Choose municipality</h2><button className="icon-button" aria-label="Close location selector" onClick={() => setOpen(false)}><X size={16} /></button></div>
      <label className="location-search">City or municipality<input autoFocus type="search" value={query} onChange={e => setQuery(e.target.value)} placeholder="Search Finnish or Swedish name" /></label>
      <button className="location-option" onClick={() => choose(null)}>Finland overview</button>
      <div className="location-results" role="group" aria-label="Municipalities">
        {testCities.map(place => <button key={`test-${place.id}`} className="location-option test-location" onClick={() => { onPreview?.(place); setOpen(false); setQuery(''); trigger.current?.focus(); }}>{place.name} test<small>Rehearsal preview · real roads, simulated conditions</small></button>)}
        {results.map(m => <button key={m.id} className="location-option" aria-pressed={selected?.id === m.id} onClick={() => choose(m)}>{m.name}{m.swedishName !== m.name && <small>{m.swedishName}</small>}<small>{municipalScenarios(m, scenarios).length ? 'Limited-area study available' : 'Geographic view'}</small></button>)}
        {state === 'loading' && <p className="muted-note" role="status">Loading municipality names…</p>}
        {state === 'unavailable' && <p className="muted-note" role="status">The municipality list is unavailable. You can still explore the globe.</p>}
        {state === 'ready' && !results.length && !testCities.length && <p className="muted-note" role="status">No matching municipality.</p>}
      </div>
    </section>}
  </div>;
}
