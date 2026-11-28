import { useEffect, useRef, useState } from 'react';
import { api, ApiError } from './client';
import type { Advice, Exercise, ExerciseRequest, Impact } from './analysis';
import type { GeographicPage } from '../geospatial/visualModes';

export function useBackendRehearsal(scope: string) {
  const controller = useRef<AbortController | null>(null);
  const [result, setResult] = useState<{ scope: string; exercise: Exercise | null; roads: GeographicPage | null; impact: Impact | null; advice: Advice | null }>({ scope: '', exercise: null, roads: null, impact: null, advice: null });
  const [working, setWorking] = useState(''), [error, setError] = useState('');
  useEffect(() => { controller.current?.abort(); setWorking(''); setError(''); return () => controller.current?.abort(); }, [scope]);
  const current = result.scope === scope ? result : { scope, exercise: null, roads: null, impact: null, advice: null };
  async function perform(stage: string, action: (signal: AbortSignal) => Promise<void>) {
    controller.current?.abort();
    const next = new AbortController(); controller.current = next; setWorking(stage); setError('');
    try { await action(next.signal); }
    catch (e) { if (!next.signal.aborted) setError(e instanceof ApiError ? e.message : 'This analysis is unavailable. Your selections are retained; please try again later.'); }
    finally { if (!next.signal.aborted) setWorking(''); }
  }
  const run = (request: ExerciseRequest) => perform('Calculating rehearsal…', async signal => {
    setResult({ scope, exercise: null, roads: null, impact: null, advice: null });
    const exercise = await api.simulate(signal, request);
    if (signal.aborted) return;
    if (exercise.request.scenario_id !== request.scenario_id || exercise.request.scenario_type !== request.scenario_type || Date.parse(exercise.request.weather_timestamp) !== Date.parse(request.weather_timestamp) || JSON.stringify(exercise.request.hypothetical_disruptions.map(c => [c.physical_segment_id,c.reason]).sort()) !== JSON.stringify(request.hypothetical_disruptions.map(c => [c.physical_segment_id,c.reason]).sort())) throw Error('Response does not match exercise');
    setResult({ scope, exercise, roads: null, impact: null, advice: null });
    try {
      const roads = await api.simulationRoads(signal, exercise.simulation_id);
      if (!signal.aborted) setResult({ scope, exercise, roads, impact: null, advice: null });
    } catch { if (!signal.aborted) setError('The calculation is available, but its map layer could not be loaded.'); }
  });
  const estimate = () => perform('Estimating modelled accessibility…', async signal => {
    if (!current.exercise) return;
    const impact = await api.impact(signal, current.exercise.simulation_id);
    if (signal.aborted) return;
    if (impact.simulation_id !== current.exercise.simulation_id || impact.scenario_id !== current.exercise.request.scenario_id) throw Error('Impact belongs to another exercise');
    setResult({ ...current, impact, advice: null });
  });
  const advise = () => perform('Preparing an evidence-based draft…', async signal => {
    if (!current.impact || !current.exercise) return;
    const advice = await api.advice(signal, current.impact.impact_id);
    if (signal.aborted) return;
    if (advice.plan.impact_id !== current.impact.impact_id || advice.plan.simulation_id !== current.exercise.simulation_id) throw Error('Advice belongs to another exercise');
    setResult({ ...current, advice });
  });
  return { ...current, working, error, run, estimate, advise };
}
