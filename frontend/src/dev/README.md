# Municipality rehearsal previews

Enter the workspace and search **Helsinki test**, **Espoo test** or **Rovaniemi test** in the municipality selector. Previews use the existing header, panels, map controls and single Cesium viewer in both local and deployed builds, separately from backend assessments. With `npm run dev`, the [standalone inspection page](http://127.0.0.1:5173/visual-test.html) remains available for source inspection.

Each preview uses official Statistics Finland municipality names/envelopes and up to 16 real named OSM road ways. Select source roads, then play, pause, reset or scrub the 12-second Baseline → Weather → Disruption → Review sequence. Simulated restrictions appear only at the disruption stage, with dashed roads and orange lock pins. “Vulnerable areas” shows exercise cards with map-focus actions. Snow and gust atmosphere is an optional, explicit assumption. No snowfall measurements or municipality-wide wind field are inferred.

**Scenario emphasis and restrictions are simulated exercise assumptions.** They are not backend assessments, temperature, observed closures, vulnerability rankings, affected populations or actual road availability. Preview conditions are never submitted to a backend endpoint and no rehearsal result is persisted. The normal backend adapter rejects `synthetic_test_preview` properties. Its scientific findings and calculations remain separate. A preview does not compute road-network accessibility, power outages or population consequences.

## Real source caches

`fixtures/roads-provenance.json` records the precise bounded source requests, geographic extent, location evidence, acquisition metadata, CRS, licence, limitations and SHA-256 for each original OSM map response. Named source lat/lon fields are placed in longitude/latitude arrays without changing coordinates. These small contemporary extracts are partial visual samples, not complete municipal routing networks or December 2025 road snapshots. OSM ways can extend outside the request box.

The Helsinki geocoding result was inspected during this task; only its verified excerpt/coordinates are recorded, and the absence of a complete cached lookup and exact retrieval instant is explicit. Espoo and Rovaniemi original lookup responses are cached. Unknown whole-database snapshot times remain null; individual OSM object timestamps are not substituted for them.

The allowlisted acquisition script `scripts/acquire-visual-test-roads.mjs` is an explicit research tool, never app geocoding/autocomplete. It uses one thread, a maximum of one Nominatim lookup per second, cached results, bounded requests and no retry loop. See the [Nominatim usage policy](https://operations.osmfoundation.org/policies/nominatim/). Initial Overpass acquisition failed and is not used as a source. Existing original source caches/provenance are not overwritten.

Road data is **© OpenStreetMap contributors**, under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/); [attribution/licensing details](https://www.openstreetmap.org/copyright). Official municipality navigation is **Statistics Finland, CC BY 4.0**, with the existing source and provenance under `public/navigation/`. Fictional style assumptions are held separately in code and are never registered in the backend dataset manifest.

## Checks and deployment boundary

`npm test` checks source hashes, geometry preservation, invalid-source rejection, fixture isolation and overlay lifecycle/styling. Production includes the labelled rehearsals and dynamically loads only the selected city's road source and compact power context. The standalone `visual-test.html`, decorative exposure scores and original large power acquisition response remain excluded. Keep the normal production build entry unchanged. These rehearsals illustrate explicit assumptions on real geometry; they are not municipal scientific assessments.

The production map can separately illustrate a verified FMI station’s **mean** wind direction and speed when its observation overlay is enabled. Gust does not supply direction, missing mean wind/direction produces no animated wind illustration, and snow is never inferred from station wind. These small canvas effects use no extra WebGL viewer, pause for reduced motion and stay hidden outside local map views.

City previews now enable the explicitly simulated atmosphere by default. It remains animated independently of the road sequence and uses the selected municipality’s navigation envelope to keep the visual illustration visible while zooming. That envelope is not a measured storm footprint or a municipality boundary polygon. Turn the atmosphere off with its existing checkbox. Reduced-motion preferences still produce a static illustration.

## Power context

The same original OSM extracts are inspected for explicitly tagged power lines, cables, substations and transformers. The current Helsinki cache contains one real substation point; the original Espoo and Rovaniemi road caches contain no power assets. Absence from these small extracts never means absence from a municipality. The existing Layers controls provide independent visibility/opacity; a gold power pin can be inspected and framed. Source coordinates and tags remain unchanged. Operating state and outage status remain null, and electrical connectivity or consequences are never inferred from proximity. No power-network simulation or backend power endpoint is claimed.

Only verified substation/transformer features receive power-asset badges; lines and cables never receive a substation icon. Selecting an asset emphasises its badge and source name. Map focus is cleared on municipality/study changes. Assumed road restrictions use long amber strokes with a dark casing and a circular lock badge, deduplicated by physical-road identity. All road positions remain the source geometry.

The Rovaniemi test additionally uses the official OSM map extract recorded in `fixtures/rovaniemi-power-provenance.json`: nine real substation features. The original response is preserved; a 9 KB compact selection retains its power elements and original referenced nodes. No power-line or cable geometry was present. The rehearsal can flag its first substation as interrupted at the disruption stage, without changing unknown source operating/outage state or inferring customer impacts. Power alerts participate in the existing notifications and map focus. Only the compact power context is loaded in deployed rehearsals; the original large acquisition response is not shipped.
