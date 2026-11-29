import { useEffect, useMemo, useState } from 'react';
import { api } from './client';
import type { Availability } from './contracts';
import { municipalScenarios, type Capabilities, type Catalog, type Exposure, type Municipality, type Radar } from './analysis';
import { type GeographicPage } from '../geospatial/visualModes';

interface EvidenceState { scope: string; loading: boolean; exposure: Exposure | null; forest: GeographicPage | null; roads: GeographicPage | null; radar: Radar | null }
export function useBackendEvidence(municipality: Municipality | null, refresh: number) {
  const [availability, setAvailability] = useState<Availability | null>(null);
  const [catalog, setCatalog] = useState<Catalog | null>(null);
  const [capabilities, setCapabilities] = useState<Capabilities | null>(null);
  const [loading, setLoading] = useState(true);
  const [scenarioId, setScenarioId] = useState('');
  const [timeSelection, setTimeSelection] = useState<{ id: string; time: string } | null>(null);
  const [evidence, setEvidence] = useState<EvidenceState>({ scope: '', loading: false, exposure: null, forest: null, roads: null, radar: null });
  const scenarios = useMemo(() => municipality ? municipalScenarios(municipality, catalog?.scenarios ?? []) : catalog?.scenarios ?? [], [municipality, catalog]);
  const scenario = scenarios.find(s => s.scenario_id === scenarioId) ?? (municipality ? scenarios[0] ?? null : null);
  const time = timeSelection && timeSelection.id === scenario?.scenario_id && scenario?.available_weather_timestamps_utc.includes(timeSelection.time) ? timeSelection.time : scenario?.available_weather_timestamps_utc.at(-1) ?? '';
  const scope = `${municipality?.id ?? 'finland'}:${scenario?.scenario_id ?? ''}:${time}:${refresh}`;
  useEffect(() => {
    const controller = new AbortController();
    setLoading(true); setAvailability(null); setCatalog(null); setCapabilities(null);
    void api.datasets(controller.signal).then(value => {
      if (!controller.signal.aborted) setAvailability(value);
    }, () => {});
    const studies = api.scenarios(controller.signal);
    void studies.then(value => {
      if (!controller.signal.aborted) { setCatalog(value); setLoading(false); }
    }, () => { if (!controller.signal.aborted) setLoading(false); });
    // Publish the catalogue independently; the full readiness audit is slower.
    // Defer that audit so it does not compete with initial catalogue validation.
    const loadCapabilities = async () => {
      if (controller.signal.aborted) return;
      try {
        const value = await api.capabilities(controller.signal);
        if (!controller.signal.aborted) setCapabilities(value);
      } catch { /* Existing capability-dependent controls remain unavailable. */ }
    };
    void studies.then(loadCapabilities, loadCapabilities);
    return () => controller.abort();
  }, [refresh]);
  useEffect(() => {
    const controller = new AbortController();
    setEvidence({ scope, loading: !!scenario, exposure: null, forest: null, roads: null, radar: null });
    if (!scenario) return () => controller.abort();
    const unavailableRadar = () => Promise.reject(new Error('Optional satellite evidence unavailable'));
    void Promise.allSettled([api.exposure(controller.signal, time || undefined), api.forest(controller.signal, time || undefined), api.roads(controller.signal), capabilities?.capabilities.satellite_observations?.demonstration_ready ? api.satellite(controller.signal) : unavailableRadar()]).then(([exposure, forest, roads, radar]) => {
      if (controller.signal.aborted) return;
      const e = exposure.status === 'fulfilled' && exposure.value.configuration.scenario_id === scenario.scenario_id && (!time || Date.parse(exposure.value.weather.reading.timestamp_utc) === Date.parse(time)) ? exposure.value : null;
      // Geometry may not be attributed to another study when summary identity cannot be checked.
      setEvidence({ scope, loading: false, exposure: e, forest: e && forest.status === 'fulfilled' && Date.parse(forest.value.timestamp_utc) === Date.parse(e.weather.reading.timestamp_utc) ? forest.value : null, roads: e && roads.status === 'fulfilled' ? roads.value : null, radar: radar.status === 'fulfilled' && radar.value.scenario_id === scenario.scenario_id ? radar.value : null });
    });
    return () => controller.abort();
  }, [scope, scenario, time, capabilities]);
  const current = evidence.scope === scope ? evidence : { scope, loading: !!scenario, exposure: null, forest: null, roads: null, radar: null };
  return { availability, catalog, capabilities, loading, scenarios, scenario, setScenarioId, time, selectTime: (time: string) => { if (scenario?.available_weather_timestamps_utc.includes(time)) setTimeSelection({ id: scenario.scenario_id, time }); }, evidence: current, scope };
}
export type BackendEvidence = ReturnType<typeof useBackendEvidence>;
