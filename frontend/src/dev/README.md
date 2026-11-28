# Isolated city visual tests

Run `npm run dev`, then open [the local visual-test page](http://127.0.0.1:5173/visual-test.html). The user explicitly authorised clearly labelled fictional examples for visual development. This page is separate from the real-data application, is gated to Vite development, and is not a production build entry.

Choose **Helsinki test**, **Espoo test** or **Rovaniemi test**. Each uses official Statistics Finland municipality names/envelopes and up to 16 real named OSM road ways. “Inspect real road sample” frames the cached roads; “Frame municipality” returns to the municipal envelope. Toggle example emphasis and two assumed obstructions independently.

**The emphasis values and obstructions are fictional UI fixtures.** They are not backend assessments, temperature, observed closures, vulnerability rankings, affected populations or actual road availability. The preview calls no backend API and persists no rehearsal result. The main application rejects the preview's `synthetic_test_preview` properties. Its data adapters, scientific findings and model calculations remain separate.

## Real source caches

`fixtures/roads-provenance.json` records the precise bounded source requests, geographic extent, location evidence, acquisition metadata, CRS, licence, limitations and SHA-256 for each original OSM map response. Named source lat/lon fields are placed in longitude/latitude arrays without changing coordinates. These small contemporary extracts are partial visual samples, not complete municipal routing networks or December 2025 road snapshots. OSM ways can extend outside the request box.

The Helsinki geocoding result was inspected during this task; only its verified excerpt/coordinates are recorded, and the absence of a complete cached lookup and exact retrieval instant is explicit. Espoo and Rovaniemi original lookup responses are cached. Unknown whole-database snapshot times remain null; individual OSM object timestamps are not substituted for them.

The allowlisted acquisition script `scripts/acquire-visual-test-roads.mjs` is an explicit research tool, never app geocoding/autocomplete. It uses one thread, a maximum of one Nominatim lookup per second, cached results, bounded requests and no retry loop. See the [Nominatim usage policy](https://operations.osmfoundation.org/policies/nominatim/). Initial Overpass acquisition failed and is not used as a source. Existing original source caches/provenance are not overwritten.

Road data is **© OpenStreetMap contributors**, under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/); [attribution/licensing details](https://www.openstreetmap.org/copyright). Official municipality navigation is **Statistics Finland, CC BY 4.0**, with the existing source and provenance under `public/navigation/`. Fictional style assumptions are held separately in code and are never registered in the backend dataset manifest.

## Checks and deployment boundary

`npm test` checks source hashes, geometry preservation, invalid-source rejection, fixture isolation and overlay lifecycle/styling. The production build was checked to contain neither `visual-test.html` nor the three test labels. The source caches are in `src/dev/fixtures/`, not `public/`, so they are not copied into the production site. Keep the normal production build entry unchanged; these examples are local visual tests, not a deployed scientific demo.
