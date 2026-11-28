import { displayTime } from '../api/contracts';
import { DWD_LEGEND } from '../geospatial/dwdWeather';
import type { useWeatherGlobe } from '../geospatial/useWeatherGlobe';

export default function WeatherGlobeControls({ weather }: { weather: ReturnType<typeof useWeatherGlobe> }) {
  return <div className="weather-globe-controls">
    <div className="context-kicker">DWD / GLOBAL FORECAST</div>
    <p className="muted-note">2 m air temperature · modelled °C. Separate from the selected study’s historical observations and rehearsal results.</p>
    {weather.product && <>
      <small>Model run: {displayTime(weather.product.run)}</small>
      <label className="analysis-field">Forecast valid time<select value={weather.time} onChange={event => weather.setTime(event.target.value)}>{weather.product.times.map(time => <option key={time} value={time}>{displayTime(time)}</option>)}</select></label>
      <label className="overlay-opacity"><span>Weather opacity</span><input aria-label="Global temperature opacity" type="range" min="20" max="100" value={Math.round(weather.opacity * 100)} onChange={event => weather.setOpacity(Number(event.target.value) / 100)} /><output>{Math.round(weather.opacity * 100)}%</output></label>
    </>}
    <p className="muted-note" role="status">{weather.status === 'unavailable' ? 'Temperature imagery is unavailable for this forecast. The geographic basemap remains available.' : weather.status === 'ready' ? 'Global forecast displayed. Fine local detail is limited by the model grid and preview resolution.' : 'Loading the provider’s advertised forecast…'}</p>
    {weather.status === 'unavailable' && <button className="text-button" onClick={weather.retry}>Check weather availability again</button>}
    <details className="weather-temperature-legend"><summary>Temperature colours · °C</summary><img src={DWD_LEGEND} alt="DWD temperature legend in degrees Celsius, from below −60 to above 40" loading="lazy" /></details>
    <p className="attribution"><a href="https://www.dwd.de/copyright" target="_blank" rel="noreferrer">Deutscher Wetterdienst · source and terms</a>. Forecasts are not live monitoring or thermal-camera imagery.</p>
  </div>;
}
