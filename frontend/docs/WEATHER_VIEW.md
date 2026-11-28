# Global weather view

Weather uses the public Deutscher Wetterdienst (DWD) WMS, layer `dwd:Aicon_reg025_fd_sl_T`, with the provider’s `aicon_reg025_fd_sl_t2m_wmc_isoarea` colour scale. It displays **modelled 2 m air temperature in °C**, not satellite thermal measurements or live monitoring. The model run and valid forecast time come from GetCapabilities; no dates are hardcoded. The default is an advertised forecast lead of at least 12 hours when available.

The forecast is separate from historical FMI station measurements, Hannes evidence, and backend road-exposure/rehearsal calculations. It never changes those inputs or scores. The provider’s legend is available in the existing Layers panel. Missing imagery leaves the geographic basemap available and reports that the forecast cannot be shown.

One global 1440 × 720 texture limits memory and requests; local zoom cannot reveal detail beyond the model/preview resolution. Mode changes preserve the camera and single Cesium viewer. Weather uses the ellipsoid to avoid projecting a global temperature texture onto regional elevation coverage.

Sources: [DWD WMS capabilities](https://maps.dwd.de/geoserver/ows?service=WMS&version=1.3.0&request=GetCapabilities), [source attribution and terms](https://www.dwd.de/copyright). Source legend colours are preserved; opacity composites the forecast with the basemap. Provider requests use the browser directly; no new account, secret or backend endpoint is required.

Imagery and terrain use independent Esri services by default. A saved ion token alone does not enable ion services. Explicit `VITE_USE_CESIUM_ION=true` opts into ion and its required source notices. Do not remove attribution while using a provider.

Verification: tested the advertised run/time request against DWD, inspected the source temperature legend and global image, and checked Weather/Terrain switching in the application. Automated checks cover advertised-time validation, request parameters, stale asynchronous results, texture limits, cleanup and camera preservation. External provider availability can change.
