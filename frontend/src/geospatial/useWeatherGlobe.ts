import { useEffect, useState } from 'react';
import { loadWeatherProduct, type WeatherProduct } from './dwdWeather';
import type { WeatherRasterStatus } from './WeatherRasterManager';

export function useWeatherGlobe(enabled: boolean) {
  const [product, setProduct] = useState<WeatherProduct | null>(null);
  const [catalogue, setCatalogue] = useState<'idle' | 'loading' | 'ready' | 'unavailable'>('idle');
  const [time, setTime] = useState(''), [opacity, setOpacity] = useState(.88);
  const [imageStatus, setImageStatus] = useState<WeatherRasterStatus>('idle');
  useEffect(() => {
    if (!enabled || product || catalogue === 'unavailable') return;
    const abort = new AbortController(); setCatalogue('loading');
    void loadWeatherProduct(AbortSignal.any([abort.signal, AbortSignal.timeout(15000)])).then(value => {
      if (!abort.signal.aborted) { setProduct(value); setTime(value.initialTime); setCatalogue('ready'); }
    }).catch(() => { if (!abort.signal.aborted) setCatalogue('unavailable'); });
    return () => abort.abort();
  }, [enabled, product, catalogue === 'unavailable']);
  return { product, time, setTime: (value: string) => { if (product?.times.includes(value)) setTime(value); }, opacity, setOpacity,
    status: catalogue === 'ready' ? imageStatus : catalogue, setImageStatus,
    retry: () => { setProduct(null); setCatalogue('idle'); setTime(''); } };
}
