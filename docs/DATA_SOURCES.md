# Dataset sources and acquisition

## Phase 14 FINPOS local source addition

National Land Survey of Finland / FINPOS, two user-supplied RINEX 3.05 navigation ZIPs, with 371 Galileo records / 28 unique IDs (27 Dec 2025) and 351 / 30 (27 Nov 2026). Actual archive/member hashes and coverage are in [GALILEO_OBSERVATIONS.md](GALILEO_OBSERVATIONS.md) and the registry. Retrieval timestamp and dataset redistribution licence are unknown. Consult [FINPOS terms](https://www.maanmittauslaitos.fi/en/finpos/kayttoehdot); do not assume another NLS product's open licence applies. Keep these metadata with any locally prepared bundle and confirm reuse permission before external redistribution.

Derived geometry run `e515a8e4133ca9f352086f76` uses only these navigation sources and the configured public study centre, not personal location records. It adds modelled E1 availability, skyplots and dimensionless DOP; no observations, positioning accuracy, authentication or emergency messages are inferred. The original source ZIPs and previous datasets remain unchanged.

Final local validation: 28 November 2026. Current facts are consolidated in FINAL_PROJECT_FACTS.md and PHASE12_REPORT.md. The source history below distinguishes genuine observations from derived relative exposure, exploratory radar changes and explicitly hypothetical rehearsal consequences; none establishes observed damage or closures.

## Study area and historical window

`data/scenarios/hannes_2025.json` configures a 1,000 m metric buffer around longitude 23.645, latitude 61.465, in Pirkkala, Finland. It is a small development area, not the municipality or the Pirkanmaa region. Metric geometry uses EPSG:3067; frontend geometry uses EPSG:4326 with longitude first. Event dates and label are user-supplied scenario inputs, not independent evidence of impacts.

The supplied event interval is December 27–28, 2025. The weather acquisition interval includes all of December 26–28 in Europe/Helsinki: UTC `[2025-12-25T22:00:00Z, 2025-12-28T22:00:00Z)`. Historical observations are retrospective evidence, not historical forecasts or validated pre-event predictions.

## Actual availability

| Dataset | Current local status | Evidence and limitations |
|---|---|---|
| OSM GraphML | Validated structural development input | 183 nodes, 368 directed edges, 1 weakly connected component; EPSG:4326; already simplified in the previous experiment |
| Road map GeoJSON | Validated geometry | 368 edges exported from the verified graph; previous GeoJSON also imported unchanged and independently checked |
| Original Overpass response | Downloaded source evidence | Preserved in `data/raw/roads/cache`; source OSM base timestamp is 2026-11-27T13:07:19Z; exact original request and retrieval timestamp unknown |
| FMI historical weather | Validated core weather coverage, with snow limitation | Station 101118; 432 values each for temperature, gust, speed, direction; every 10 minutes; all 432 snow-depth values are missing |
| Original FMI metadata/responses | Downloaded source evidence | Four metadata XML files and three daily response XML files preserved; response request sidecars record URLs, retrieval times and hashes |
| Tree Cover Density | Validated real native-grid subset | 2018 v020, 10 m; verified product codes; full study-area value coverage |
| GHS-POP | Validated real native-grid subset | R2023A V1_0, epoch 2020, 100 m; modelled residential people/cell; full study-area value coverage |
| Luke forest characteristics | Validated real native-grid subset, optional | MS-NFI 2023, 16 m, stand mean height in dm; valid estimates cover only 13.99% of study cells |
| LIPAS public facilities | Validated public listings and associations | 82 source records; ten selected, eight associated, two unmatched; no verified emergency designation/readiness/capacity |
| Sentinel-1A radar pair | Acquired and validated; exploratory analysis available | 17/29 December 2025 descending orbit 153 VV/VH; 30,331 common valid pixels, independent of exposure |
| Electricity, Digiroad, Sentinel-2, historical outages | Pending, optional | No corresponding local dataset acquired |

The registry provisionally marks roads, historical weather, tree cover and population as required for the intended combined analysis. These required inputs are now locally available. This is a development availability checklist, not an agreed scientific completeness criterion. Luke and other sources are optional until scenario design establishes their necessity. Missing required entries are reported by the API. The legacy dataset-level `simulation_ready` flag remains conservatively false; the dedicated simulation/impact/preparedness services and aggregate capability map now report the implemented defensive baseline workflow separately. Galileo OSNMA/EWSS demonstrations are deferred and are not operational integrations.

The previously downloaded airport sample in the user's Downloads directory was inspected read-only. Its timestamp columns show November 27, 2026, and its columns include minimum temperature and wind speed. It is outside the Hannes period and was neither imported nor used. Files outside this repository were not edited.

## Registry and validation contract

`data/manifest.json` stores Pydantic-validated metadata. `docs/planned_datasets.json` is a reusable pending-source catalog; seeding adds only missing IDs. Planned sources have no local availability claim. Unknown metadata is serialized as null. `docs/raster_products.json` contains the verified selected raster products; their measured file metadata is in the registry and validation reports. Application datasets must be real. Temporary synthetic test fixtures never enter the project registry and are never labelled real, including in temporary acquisition test registries.

Metadata supports provider, URL, acquisition method/time, file format, observation interval, reference year, coverage/bounds/CRS/resolution/units, byte size, SHA-256, license/attribution, validation errors and limitations. Source versus derived representation and provenance are explicit. Import/check timestamps are distinguished from unknown original acquisition timestamps. The weather file's interval describes observations, not its 2026 retrieval date.

Registration is an upsert by ID; other valid entries are retained. Duplicate IDs or invalid JSON are rejected. Paths must be project-relative, without traversal; symlinks leaving the configured project are rejected. Registry replacement is atomic using a temporary file, fsync and rename. Run acquisition/registration commands sequentially: this lightweight registry supports one writer, with concurrent read-only API access. No database or write API has been added.

Validation reads originals without modifying them. Raster checks include CRS, bounds, dimensions, bands, resolution, NoData, dtype and area intersection. Vector checks include CRS, geometry types/count/validity/emptiness, bounds and area intersection. Graph checks include directed parallel edges, coordinate availability, CRS, nonempty nodes/edges, weak components and required edge attributes (`osmid`, `highway`, nonnegative finite `length`). Weather checks include explicit timestamp offsets, historical coverage, duplicates/gaps, core parameters, documented units and invalid/missing values. Raw responses are retained evidence and are not promoted to analysis-ready merely because they exist.

Checksums identify inspected file bytes. API reads check local existence and size/mtime against validation evidence; missing files report unavailable, changed files report downloaded and require revalidation. This lightweight check does not rehash large files on every HTTP request. Structural validation does not prove product accuracy, thematic completeness, or scientific suitability. NoData and product-specific missing flags must never be treated as zero.

## OSM roads

Sources: [OSMnx documentation](https://osmnx.readthedocs.io/), [OSM licensing](https://www.openstreetmap.org/copyright).

Attribution: © OpenStreetMap contributors. The provider documents the Open Database License (ODbL); registry license is `ODbL-1.0`.

Run from the repository root:

```sh
conda run -n cutoff python -m scripts.acquire_roads --offline
# Uses a valid project copy first, then ~/cutoff-data-test/.
conda run -n cutoff python -m scripts.acquire_roads
```

The command verifies a graph before reuse and avoids downloading an already available suitable development copy. Imported GraphML is copied unchanged to `data/processed/roads/roads.graphml`; the earlier exported GeoJSON is retained unchanged under `data/processed/roads/imported/`. A consistent map export is saved as `data/processed/roads/roads.geojson`. Original Overpass response bytes are copied into raw cache storage. GraphML and GeoJSON are derived representations, not original OSM provider responses.

The imported graph reports creation date `2026-11-27 15:08:33` without a timezone. Its original retrieval time, `retain_all` choice and driving filter cannot be reconstructed confidently. It is already simplified; no additional simplification was applied. The cache contains all imported graph node IDs, but the original HTTP request is unavailable. The source snapshot postdates Hannes. Graph/edge extent is approximately `[23.6262767, 61.4560117, 23.663728, 61.4718315]` in EPSG:4326. Boundary-connected edges may extend beyond the 1 km circle.

If no valid local graph exists, the command enables project-local caching and requests a small `drive` network with `simplify=False`, `retain_all=True`, and boundary-connected edges retained. OSMnx's distance selection uses a bounding box; exact area intersection is checked separately. Requests time out after 30 seconds; recursive Overpass retry statuses are intercepted and fail after one attempt. Acquisition stops on failure. No missing connectivity is silently filled in, and baseline disconnected components must never be attributed to the storm.

## FMI weather

Official sources: [open data](https://en.ilmatieteenlaitos.fi/open-data), [WFS manual](https://en.ilmatieteenlaitos.fi/open-data-manual-fmi-wfs-services), [WFS examples](https://en.ilmatieteenlaitos.fi/open-data-manual-wfs-examples-and-guidelines), [download observations](https://en.ilmatieteenlaitos.fi/download-observations), [license](https://en.ilmatieteenlaitos.fi/open-data-licence), [WFS endpoint](https://opendata.fmi.fi/wfs).

The script checks ListStoredQueries, DescribeStoredQueries and a small historical station-discovery response before constructing the station request. The advertised observation query is `fmi::observations::weather::timevaluepair`. Historical metadata identifies Tampere-Pirkkala lentoasema (airport), FMISID `101118`, coordinates latitude 61.41940, longitude 23.62256, source coordinate CRS EPSG:4258. Coordinates are transformed into EPSG:4326 using GML authority axis ordering. This station is outside the small development circle and is contextual weather evidence, not a measurement at every road segment.

Verified provider parameter metadata defines:

| Parameter | Meaning | Unit | Actual valid values |
|---|---|---|---:|
| `wg_10min` | Maximum gust over ten minutes | m/s | 432 |
| `ws_10min` | Ten-minute mean wind speed | m/s | 432 |
| `wd_10min` | Ten-minute mean wind direction | deg | 432 |
| `t2m` | Air temperature (provider's one-minute mean) | degC | 432 |
| `snow_aws` | Snow depth | cm | 0; all 432 values missing |

Actual observation timestamps run from 2025-12-25T22:00:00Z through 2025-12-28T21:50:00Z, at 600-second intervals, equivalent to December 26 00:00 through December 28 23:50 in Finland. There are 2,160 long-table rows, including retained missing snow observations. The four core series have no missing measurements or timestamp gaps in this download. Sampling every ten minutes is distinct from each parameter's provider aggregation interval. No wind-speed substitution, interpolation or forecast conversion is performed.

```sh
conda run -n cutoff python -m scripts.acquire_weather
```

Successful metadata and daily responses are cached under `data/raw/fmi/`; repeated identical acquisition uses these cached bytes. The normalized long table is `data/processed/weather/hannes_2025_observations.csv`. Requests have a 10-second connection timeout, 30-second read timeout and at most two transport attempts per URL. A persistent failure stops further acquisition and directs the operator to manual import. Provider licensing is CC BY 4.0; attribution: Finnish Meteorological Institute.

### Exact manual weather fallback

1. Open [Download observations](https://en.ilmatieteenlaitos.fi/download-observations). Select weather observations and Tampere-Pirkkala airport; verify that the station corresponds to FMISID 101118.
2. Select December 26–28, 2025, the finest available appropriate interval (prefer ten minutes), and gust speed, wind speed, direction and air temperature. Include snow depth only if offered. Export CSV with units and its timezone documented. Do not choose daily minimum temperature as a replacement for instantaneous air temperature.
3. Respect the export's displayed timezone. If times are UTC, include observations spanning December 25 22:00 through December 28 21:50 UTC. Download the extra preceding date if the interface selects full UTC days, then explicitly restrict to the requested interval before import. Retain the unedited original export separately in `data/raw/fmi/`. Do not label November 2026 observations as Hannes data.
4. Either prepare a long CSV with columns `timestamp,station_id,parameter,value,unit` (timestamp includes a UTC offset; station ID 101118; parameters/units exactly as above), or provide an explicit mapping for the wide export. Missing values remain empty/NaN, not zero. Optional `latitude,longitude` must be geographic coordinates with documented provenance.
5. Import and validate:

```sh
conda run -n cutoff python -m scripts.acquire_weather --import-csv data/raw/fmi/manual_hannes_long.csv
# For an unmodified wide export, supply a mapping whose column names match its actual header:
conda run -n cutoff python -m scripts.acquire_weather --import-csv data/raw/fmi/manual_hannes_wide.csv --column-map data/raw/fmi/manual_column_map.json
```

A mapping's structure is shown below. Replace the measurement column names with the exact names in the actual export; the listed names are a format example, not evidence that a particular export contains them. Set `timezone` to the export's verified timezone. The raw CSV and mapping are copied to `data/raw/fmi/imports/` without editing. Wrong dates, missing core parameters, undocumented units, and incomplete coverage will fail validation rather than being repaired.

```json
{
  "year": "Year", "month": "Month", "day": "Day", "time": "Time [UTC]",
  "timezone": "UTC", "station_id": "101118",
  "measurements": [
    {"column": "Gust speed [m/s]", "parameter": "wg_10min", "unit": "m/s"},
    {"column": "Wind speed [m/s]", "parameter": "ws_10min", "unit": "m/s"},
    {"column": "Wind direction [deg]", "parameter": "wd_10min", "unit": "deg"},
    {"column": "Air temperature [degC]", "parameter": "t2m", "unit": "degC"}
  ]
}
```

## Tree Cover Density, GHSL and cloud-optimized access

Official sources: [CLMS](https://land.copernicus.eu/), [Copernicus Data Space CLMS documentation](https://documentation.dataspace.copernicus.eu/Data/CopernicusServices/CLMS.html), [GHSL download wizard](https://human-settlement.emergency.copernicus.eu/downloadWizard.php), [FMI cloud-optimized index](https://copernicus.data.lit.fmi.fi/index.html).

The FMI service index and its [land](https://copernicus.data.lit.fmi.fi/land/index.html) and [GHSL](https://copernicus.data.lit.fmi.fi/ghs/index.html) child indexes were inspected. Local HTML evidence is in `data/raw/copernicus/access_metadata/`. The land index advertises TCD 2012/2015 COGs and a 2018 10 m product/VRT, including Finland tiles. This is an access option, not proof of a suitable locally validated product. The GHSL index advertises a 2015 population epoch, R2019A, 250 m COG; it does not establish availability of the preferred 100 m population product. Do not silently substitute that 250 m product for a 100 m requirement.

Phase 4A acquired the real products documented in the section below. The following procedure remains available for deliberate alternate-product selection or manual fallback:

1. In CLMS, select Tree Cover Density and review a reference year preceding December 2025 (for example an offered 2018 or later pre-event product). Read product documentation and verify units, resolution, NoData codes, release and reuse terms. Select the Finland tile covering the study buffer, or use the FMI index's verified COG/VRT URL and a bounded Rasterio/GDAL window in its native CRS. Do not fetch an entire European/global product.
2. In the GHSL wizard, choose Resident population grid (GHS-POP), a suitable documented epoch, 100 m if available, and the tile containing the study area. Record whether the epoch is an estimate or projection. Preserve the product citation/use conditions supplied by the wizard. It is an estimated residential population grid, not live people or individual positions.
3. Store original limited downloads in `data/raw/copernicus/` or `data/raw/ghsl/`; derived clips belong in `data/processed/`. Retain URLs, retrieval time, product version/reference year, CRS, units, spatial resolution, license, citation and clipping steps. Do not infer any of these from the desired target alone.
4. Write a dataset metadata JSON using the schema/example below and the existing ID `tree_cover_density` or `ghsl_population`; register it, then run the validator. Content-specific flags and scientific fitness still require review after structural validation.

## Luke forest characteristics

Source: [Luke file service](https://kartta.luke.fi/index-en.html), its linked Atom feed, and the 2023 product README. The page states CC BY 4.0 licensing. Its 2023 MS-NFI listing specifies stand mean height in **decimetres**, and special values 32766 (unavailable estimate) and 32767 (excluded land/outside country). Do not treat these flags as forest height or zero. Phase 4A acquired a limited subset of the linked real 2023 stand-height file; metadata and the sparse valid-height coverage are reported below.

For manual acquisition: follow the Luke page to Paituli; select a pre-storm MS-NFI release, theme and map sheet intersecting the development buffer; download only that sheet/area, plus its README/license. Retain the original under `data/raw/luke/`, register `luke_forest` with the exact product's metadata and documented scale/units, then validate the file. No tree-fall hazard interpretation is implemented.

## Other planned sources

OSM public facilities, simplified electricity infrastructure, Digiroad, Sentinel-1, Sentinel-2 and historical outage reports are pending/optional. Their concrete releases, observation dates, coverage and product licenses remain unknown. A pending real-source electricity entry does not assert that a real topology has been acquired. Synthetic application alternatives are prohibited; unavailable real inputs remain unavailable. No Sentinel scenes, outage evidence or Galileo service data have been acquired or simulated.

## Generic registration and validation

Example metadata structure (replace all nulls only with verified metadata, and use an actual downloaded file):

```json
{
  "dataset_id": "tree_cover_density",
  "name": "Copernicus Tree Cover Density",
  "provider": "Copernicus Land Monitoring Service",
  "data_category": "real",
  "status": "downloaded",
  "required": true,
  "local_path": "data/raw/copernicus/selected_tcd.tif",
  "file_format": "geotiff",
  "representation": "source",
  "source_url": null,
  "acquisition_timestamp": null,
  "reference_year": null,
  "license": null,
  "units": null,
  "limitations": ["Complete product provenance before scientific use."]
}
```

```sh
conda run -n cutoff python -m scripts.register_dataset --planned
conda run -n cutoff python -m scripts.register_dataset path/to/verified_metadata.json
conda run -n cutoff python -m scripts.validate_data --dataset-id tree_cover_density
conda run -n cutoff python -m scripts.validate_data
```

Registration alone is not validation. Full metadata upserts replace the selected entry; preserve its prior verified fields in your metadata JSON. The validation CLI skips unacquired entries and retained source evidence, prints descriptive outcomes, and exits nonzero when an inspected analysis representation is invalid or missing. Run all commands sequentially. The read-only API never triggers downloads and returns only project-relative local paths; invalid registries fail with a generic 503 rather than leaking filesystem details.

## Verification notes

The final offline backend test run passed 80 tests, including the original 17. All 12 registered local files matched their recorded SHA-256 checksums. Imported GraphML, original GeoJSON and the Overpass cache were confirmed byte-identical to their external source copies. The real-registry API was checked through FastAPI TestClient: health, dataset list/status/detail and documentation routes returned 200; unknown dataset IDs returned 404; responses contained no absolute project path.

GeoPandas emits a warning when reading the imported/exported road `reversed` attribute: the mixed original representation is retained as a string. Geometry validation succeeds. Directed connectivity and parallel edges are read from GraphML, not inferred from this GeoJSON attribute. This is a representation limitation, not evidence of road damage.

## Phase 4A — acquired real satellite-derived rasters

Application data is strictly real. No fictional geography, population, forest, infrastructure or emergency records are generated. Synthetic data is restricted to isolated temporary unit fixtures and is never labelled real or written to the application registry.

### Acquisition extent

The actual directed road graph still contains 183 nodes and 368 edges. Its metric geometry bounds are `[320219.946550, 6818158.967726, 322258.227366, 6819933.080121]` in EPSG:3067. The original 1 km circle bounds are `[320256.173266, 6818182.408033, 322256.173266, 6820182.408033]`.

The bounding rectangle of both geometries was expanded by **500 m on every side**, a development context margin for later spatial analysis, not an observed hazard distance. Required raster bounds are:

- EPSG:3067: `[319719.946550, 6817658.967726, 322758.227366, 6820682.408033]`.
- EPSG:4326 envelope, longitude first: `[23.614764182, 61.450635382, 23.674593704, 61.479133579]`.

Exact values and the method are stored in `data/scenarios/hannes_2025_raster_extent.config.json` and each raster's provenance. Native-grid window bounds are larger because of pixel alignment and projection. The scenario remains the original small Pirkkala circle, not the municipality or region.

### Exact selected products and access

1. **Copernicus HRL Tree Cover Density 2018, 10 m, tile E50N43, advertised version identifier v020**. The exact public [FMI access copy](https://copernicus.data.lit.fmi.fi/land/eu_forestcover/fi/TCD_2018_010m_E50N43_03035_v020.tif) is linked from the provider's land index. [CLMS product manual, Table 3](https://land.copernicus.eu/en/technical-library/hrl-forest-2018/@@download/file) defines valid percentages 0–100 and excludes 254 (unclassifiable) and 255 (outside). The actual access file additionally declares NoData 240; that file-level mask is respected. Version is recorded as the advertised `v020` identifier, without assuming a newer annual product version. [CLMS data policy](https://land.copernicus.eu/en/data-policy) permits full, free and open reuse with attribution and a modification notice. Attribution is included in registry entries and previews.
2. **GHS-POP R2023A, epoch 2020, World Mollweide, 100 m, V1_0, tile R2_C20**. The exact [regional archive](https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_POP_GLOBE_R2023A/GHS_POP_E2020_GLOBE_R2023A_54009_100/V1-0/tiles/GHS_POP_E2020_GLOBE_R2023A_54009_100_V1_0_R2_C20.zip) is linked from JRC's distribution directory. The original 8,002,777-byte archive is retained, including its original GeoTIFF, input metadata workbook and light product report. The TIFF is accessed directly inside the archive; it is not resampled. [JRC's product metadata](https://human-settlement.emergency.copernicus.eu/data/ghs_pop2023.json) states modelled residential **people per cell**, not density or exact census counts; 2020 is an estimate, while 2025 and 2030 are projections. NoData is -200. The [distribution copyright file](https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_POP_GLOBE_R2023A/GHS_POP_E2020_GLOBE_R2023A_54009_100/V1-0/copyright.txt) specifies CC BY 4.0.
3. **Luke MS-NFI Raster Maps 2023, stand mean height, `keskipituus_vmi1x_1923.tif`**, optional. The exact [public raster](https://www.nic.funet.fi/index/geodata/luke/vmi/2023/keskipituus_vmi1x_1923.tif) is linked by [Luke's 2023 Atom feed](https://kartta.luke.fi/inspireatom/MVMI-2023.xml). The [product README](https://kartta.luke.fi/README-2023.txt) documents 16 m cells in ETRS-TM35FIN, native height units **dm** (multiply by 0.1 for metres), and reserved codes 32766/32767. CC BY 4.0 attribution is retained. It is a modelled stand statistic with mixed underlying imagery/field years, not individual-tree height. Only 13.99% of study-area cell centres have valid height estimates; non-forestry/excluded cells remain missing even where TCD observes trees.

Source metadata HTML/JSON/JavaScript/README/Atom documents are preserved under `data/raw/{copernicus,ghsl,luke}/metadata/`. The initial CLMS website request timed out; the advertised public FMI copy and cached official manual supplied access/definitions. No authentication was bypassed.

### Original evidence, derived windows and bounded access

Tree-cover acquisition preserved 262,144 provider bytes from the 64,823,375-byte tile. Luke acquisition preserved 983,040 bytes from the 1,855,625,781-byte source. Original HTTP ranges, per-block SHA-256, ETag, source size and retrieval times are retained in raw range caches. These caches are explicitly partial original provider evidence, not mislabelled full GeoTIFF downloads. GHSL retains its original regional ZIP. No global raster was downloaded.

The reusable `RangeCache` refuses full HTTP 200 responses to range requests before consuming their bodies, checks Content-Range/object identity, and limits each acquisition to 32 MiB, 128 requests, a 120-second scheduling budget, two transport attempts, and 10/25-second connection/read timeouts. The regional archive helper limits downloads to 32 MiB with bounded attempts/timeouts. Pixel extraction is limited to two million cells. Cached bytes/archives are hash-checked. Repeat acquisition succeeds offline from preserved data; it does not automatically poll immutable version URLs for newer products.

Derived GeoTIFFs retain original values, dtype, native grid and NoData/masks. No resampling, missing-to-zero conversion, smoothing, population totals or impact calculations are performed. Detailed statistics exclude provider masks, special codes, non-finite values and undocumented out-of-range values. Unknown out-of-range values invalidate the product. Structural/domain checks are distinct from scientific suitability and from coverage of future disruption scenarios.

```sh
# From repository root, using the existing environment; execute sequentially.
conda run -n cutoff python -m scripts.acquire_tree_cover
conda run -n cutoff python -m scripts.acquire_population
conda run -n cutoff python -m scripts.acquire_forest_height
conda run -n cutoff python -m scripts.validate_data
conda run -n cutoff python -m scripts.report_rasters
conda run -n cutoff python -m pytest backend/tests -v
```

`docs/raster_products.json` is the verified default selection. A deliberate alternative can be supplied as a complete `RasterProduct` JSON with `--product-metadata`. Its version/year/quantity/units/license and documented special codes must be verified before use; they are not guessed from filenames or desired targets. Native population count rasters remain on their equal-area grid. Reprojection with a population-conservation rule is outside Phase 4A.

### Manual fallback (not currently required)

All three selected products were acquired; no manual action is needed for Phase 4A completion. If reproducing on another machine:

- **TCD:** follow the FMI land index to `fi/TCD_2018_010m_E50N43_03035_v020.tif`, or select the exact 2018 10 m/v020 product and covering tile in CLMS (sign in normally if requested). Download this regional tile rather than a European/global mosaic. Preserve it under raw Copernicus storage and run `conda run -n cutoff python -m scripts.acquire_tree_cover --import-raster data/raw/copernicus/actual_download.tif`.
- **Population:** in the GHSL wizard choose Resident population (GHS-POP R2023A), epoch **2020**, **World Mollweide / 100 m**, **V1_0**, tile **R2_C20**. The exact ZIP above is only about 8 MB; do not select the 4.7 GB global archive. Preserve the original archive; extract its identically named `.tif` if using local import, then run `conda run -n cutoff python -m scripts.acquire_population --import-raster data/raw/ghsl/actual_download.tif`.
- **Optional height:** use the exact 2023 Luke Atom entry for `keskipituus`, with its README. Prefer the normal range-based command or QGIS/GDAL limited-window access to the advertised public URL. Do not download the entire 1.86 GB country raster unnecessarily. If limited access fails, leave height unavailable; do not replace it with invented values. For an already obtained authentic 16 m native-grid subset, use `conda run -n cutoff python -m scripts.acquire_forest_height --import-raster data/raw/luke/actual_subset.tif`.

Imports copy originals without overwriting different bytes. Operators must verify imported files' identity against the selected product documentation; matching CRS/resolution alone cannot establish the year or provider. Imported source evidence and extracted derived windows are registered separately.

### Current readiness

At Phase 4A completion there were 24 registry entries: **7 validated representations, 11 downloaded source-evidence records, and 6 optional pending sources**. Phase 4B adds the derived datasets documented below. All required local inputs are available. The API's `ready_for_analysis` denotes only this declared-input checklist; `simulation_ready` is explicitly **false**. No simulation, hazard scoring, population isolation or AI implementation has been added. Luke's valid-height gaps, baseline year differences, contemporary OSM and missing FMI snow observations remain explicit limitations.

Actual per-file statistics and checksums follow. `data/results/raster_metadata_summary.json` and the individual `*_validation.json` files contain complete machine-readable records. PNG previews under `data/results/previews/` show real values with OSM roads, the 1 km boundary, native CRS, units, year and attribution. Preview geometry is not a frontend feature.

| Metadata | Tree cover | Population | Stand height |
|---|---|---|---|
| Filename | data/processed/copernicus/hannes_2025_tree_cover_density_2018.tif | data/processed/ghsl/hannes_2025_ghsl_population_2020.tif | data/processed/luke/hannes_2025_luke_forest_2023.tif |
| File size (bytes) | 46007 | 6077 | 17322 |
| Reference year | 2018 | 2020 | 2023 |
| Product version | v020 (advertised tile identifier) | R2023A V1_0 | MS-NFI 2023; keskipituus_vmi1x_1923.tif |
| CRS | EPSG:3035 | ESRI:54009 | EPSG:3067 |
| Bounds (native CRS) | [5043870.0, 4331190.0, 5047590.0, 4334870.0] | [1487200.0, 7014200.0, 1491800.0, 7017000.0] | [319712.0, 6817648.0, 322768.0, 6820688.0] |
| Dimensions (width × height) | 372 × 368 | 46 × 28 | 191 × 190 |
| Pixel resolution (m) | [10.0, 10.0] | [100.0, 100.0] | [16.0, 16.0] |
| Bands | 1 | 1 | 1 |
| Data type | ['uint8'] | ['float64'] | ['uint16'] |
| NoData | [240.0] | [-200.0] | [32767.0] |
| Valid / missing pixels | 136896 / 0 | 1288 / 0 | 7558 / 28732 |
| Valid min / max | 0.0 / 100.0 | 0.0 / 83.28484344482422 | 0.0 / 307.0 |
| Valid study cell centres | 31367 / 31367 | 312 / 312 | 1713 / 12244 |
| Units | % | people/cell | dm |

SHA-256 of the derived native-grid rasters:

- `tree_cover_density`: `f7ee75d5ba257ec2ab2e9f943480a843fb637fd3a429abcfffd009ca470e8097`
- `ghsl_population`: `98bcee1b7791ccdbfbbb32fa48b48a080a21e8113cac362c478a3cd575e3245b`
- `luke_forest`: `cd7dd3d8635be06a21bbfe2bc3e072405f5b0533ddd3c597e3fc0acb004b998d`

Final Phase 4A verification: **101 tests passed** in the existing cutoff environment. All 18 registered local file checksums matched. All three extracted raster arrays were compared directly with their original provider windows (cached ranges or the retained ZIP), confirming unchanged values and no resampling. Those comparisons used no new provider requests. The real-manifest dataset API reports no missing required datasets and `simulation_ready: false`. All 24 application registry entries are classified real. Existing road/weather checks still pass. No dependencies were installed, no frontend files were changed, and no commits or pushes were made.

## Phase 4B — offline preprocessing and integration

### Configuration and reproducibility

`data/scenarios/hannes_2025_preprocessing.config.json` and `PreprocessingConfig` define EPSG:3067 metric analysis, EPSG:4326 map output, a default 50 m road buffer, and sensitivity widths 25/50/100 m. These are engineering choices, not scientifically validated failure thresholds. The original 1 km Pirkkala study circle and the existing road-aware 500 m acquisition margin remain unchanged. Required bounds are checked before processing buffers.

All application inputs are verified real, validated registry entries with matching SHA-256 before processing. Optional missing height is permitted; present but corrupt height is rejected. No provider requests or downloads occur. Processing uses a temporary complete generation, validates exports, checks source integrity again, then publishes the generation and atomically replaces registry metadata. Acquired rasters, weather CSV, GraphML, source archives and raw provider material are never overwritten.

The run ID hashes source checksums and relevant product semantics, the complete scenario/extent/preprocessing configuration, and preprocessing source-code hashes. Completed versioned outputs are immutable. A valid identical rerun is a no-op, preserving file bytes and processing time; changed inputs/configuration/code create another generation. Reproducibility is within the existing cutoff environment; dependency upgrades are not part of this phase. The latest report is `data/results/preprocessing_report.json`. It contains exact relative paths, individual output/preview hashes, processing time, source attribution/licenses, validation results and limitations. The registry stores six feature/summary exports plus the report, with direct parent dataset IDs, source metadata/checksums and pipeline provenance.

```sh
conda run -n cutoff python -m scripts.preprocess_data
conda run -n cutoff python -m scripts.preprocess_data --buffer 25
conda run -n cutoff python -m scripts.preprocess_data --buffer 100
conda run -n cutoff python -m pytest backend/tests -v
```

`--buffer` changes the main road-layer association; all three sensitivity widths are always calculated. `CUTOFF_PREPROCESSING_CONFIG_PATH` selects the project-relative configuration file through centralized settings. Output paths cannot escape the project or target raw storage. Execute writers sequentially. HTTP requests never run preprocessing. `/api/v1/preprocessing/status` uses registry/file metadata and checks configuration/code freshness; full file hashes are verified by explicit CLI runs. Missing, changed or revalidated-to-different-byte outputs are stale against the published report's checksums. `/api/v1/preprocessing/report` returns the actual report with current readiness overlaid. Both keep `simulation_ready: false`.

### Roads and physical references

The actual graph retains **183 nodes, 368 directed keyed edges, and one weakly connected component**. All node IDs are exported, including isolated nodes if present in future inputs. IDs are stored as exact strings with original identifier-type columns, avoiding map-client integer precision loss. Stable edge IDs hash the typed `(u,v,key)` identity. Parallel graph edges remain separate.

**337 source edge geometries** are retained; **31 missing geometries** are explicitly flagged as straight lines derived only from their actual endpoint coordinates. No invalid stored geometries were found. Stored source lengths remain separate from EPSG:3067 geometry lengths. Highway/name/bridge/tunnel/access/oneway attributes are retained; absent source attributes remain null. Directed bearings are endpoint-chord bearings clockwise from north, not local directions along every bend; closed loops have null bearing.

A conservative physical reference requires the same undirected endpoint identities, original OSM identifier set, and exact normalized metric geometry. This yields **209 physical-segment references**, preserving all 368 directed edges. Opposite directions can share one physical reference. Total directed geometry length is **43,512.358835 m**; counting physical references once gives **23,223.432885 m**, of which **21,339.939570 m** lies inside the study polygon. These are geometry-supported development totals, not a complete surveyed physical asset inventory. Distinct source identities remain distinct even if an underlying real-world asset might overlap.

### Native-grid forest statistics and exclusions

Metric buffers are transformed to each native raster CRS, with densified boundaries, rather than resampling raster values. A pixel is selected when its centre lies in the buffer. For each physical segment/width, outputs retain mean/maximum/median, selected/valid/excluded counts, valid-data fraction, footprint fraction, source ID and reference year. Outside-raster cells are counted separately. Valid zero cover/height remains zero; absent statistics remain null. Integrated directed road features join the selected width by physical reference. There are **627 sensitivity buffer features**.

| Buffer radius | Physical segments | Tree-cover availability | Unweighted mean of segment mean cover | Height available / unavailable |
|---|---:|---:|---:|---:|
| 25 m | 209 | 209; all sampled pixels valid | 14.269327% | 75 / 134 |
| 50 m | 209 | 209; all sampled pixels valid | 20.251437% | 93 / 116 |
| 100 m | 209 | 209; all sampled pixels valid | 24.519773% | 150 / 59 |

No road buffers extend beyond valid TCD footprint/coverage in this run. The maximum tree-cover sample is 98% for 25/50 m buffers and 100% for 100 m buffers. These unweighted segment means are descriptive features, not network-wide areal tree coverage or hazard scores. Buffers overlap, so summed sample counts are not unique forest pixels or regional totals.

Only valid Luke values are multiplied by **0.1 dm-to-m**. The default 50 m analysis has valid height samples for 93 physical segments; all are partial, while 116 have null height mean/max/median. The mean of available segment mean heights is **11.353118 m**, with maximum observed buffer sample **29.7 m**. Optional height gaps do not remove road segments.

The preserved provider README distinguishes **32766**, an unavailable estimate (for example due to clouds), from **32767**, outside eligible forestry land or outside Finland. Code 32767 alone cannot reliably distinguish water, built-up land, other ineligible land and outside-country conditions. At 50 m there are **0 code-32766 samples**, **13,850 code-32767 samples**, and **0 other invalid in-footprint samples**, summed over overlapping physical buffers. At 4,588 of those missing-height cell-centre samples the 2018 TCD value is positive. This point association compares actual products at locations; it does not resample them or infer height. Different reference years, grids and forestry definitions prevent treating missing Luke values as zero or deriving fabricated height from TCD.

### Population cells, boundaries and conservation

All **1,288 acquired native context cells** are retained with original counts, original tile row/column, native bounds/centre/CRS, projected centre, positive-area intersection fraction, inclusion/validity status, source dataset ID and reference year. Cell IDs hash the product/version/epoch/native tile identity and original tile row/column, not the acquired clip's new origin. Polygons are transformed to EPSG:3067 and EPSG:4326; population values are neither resampled nor rounded. Zero population is valid; missing values would remain null. This context contains **574 valid zero cells** and no missing cells.

Default inclusion counts each valid full cell with strictly positive study-area overlap. There are **355 included cells**, of which the study boundary intersects 84 cells partially. Cells touching only a boundary without positive area are excluded. Full cells remain uncut in the exported geometry and are marked explicitly; all outside-study context rows remain present with `included: false`.

| Selection / conservation check | Estimated people |
|---|---:|
| Original acquired context, 1,288 valid cells | 8403.590360343456 |
| EPSG:3067 GeoPackage context | 8403.590360343456 |
| EPSG:4326 GeoJSON context | 8403.590360343456 |
| Geometry transformation / export delta | 0 |
| Default full intersecting cells, 355 cells | 3035.0606924612075 |
| Cell-centre-in-study comparison | 2792.4799865800887 |
| Uniform within-cell area-weighting comparison | 2757.9847194246795 |
| Full-cell minus uniform area-weighted comparison | 277.075973036528 |

Area weighting explicitly assumes uniform population distribution inside each native cell; it is a sensitivity comparison, not exact residential allocation. Different selections change the domain, not the original cell values. Full-cell selection includes population assigned to boundary cells outside the circle. Conservation is tested for each cell's original value and across both exports; no duplicate cells occur. These are modelled 2020 residential estimates, not live people, vulnerable-client records, isolated population or crisis consequences. No road-node assignment is performed.

### Historical weather and station association

The complete **2,160-row** long table is preserved: 432 ten-minute timestamps for each of five parameters, including 432 explicitly missing snow measurements. Both UTC and Europe/Helsinki local timestamps are exported. Metadata verifies station **101118**, normalized coordinates **61.41940 N, 23.62256 E**, units, duplicate absence and full temporal grids. EPSG:3067 distances are **5,220.611823 m to the study centre** and **4,220.693846 m to the study polygon**. The polygon is the existing numerical approximation of the configured circular area.

| Actual summary | Acquisition: local Dec 26–28 | Event: local Dec 27–28 |
|---|---:|---:|
| Maximum gust | 20.4 m/s | 20.4 m/s |
| Mean wind speed | 4.638888889 m/s | 5.633680556 m/s |
| Maximum wind speed | 11.6 m/s | 11.6 m/s |
| Temperature range | -4.5 to 4.3 °C | -4.5 to 3.0 °C |
| Circular mean ordinary wind direction | 295.916031° | 292.817420° |
| Valid observations per core parameter | 432 / 432 | 288 / 288 |
| Snow observations missing | 432 / 432 | 288 / 288 |

Peak gust occurs at **2025-12-27 22:00 UTC / 2025-12-28 00:00 Europe/Helsinki**. The ordinary ten-minute wind direction at that timestamp is **337°**; actual gust direction is not measured by this dataset and remains null. Circular means use sine/cosine components; a cancelling resultant is undefined/null, not an arithmetic degree mean. No missing snow is replaced with zero. This single station does not establish spatially varying road weather or uniform local wind conditions. Observations support retrospective rehearsal, not historical forecasts or validated pre-event prediction.

### Outputs and engineering previews

Exact current paths/checksums are in the latest report and registry. Files are versioned rather than overwriting the acquired Phase 4A subsets. GeoPackage is an analytical file format, not a new database service. The road package includes `nodes`, `directed_edges`, `physical_segments`, and `road_buffers` layers. GeoJSON uses EPSG:4326, while analytical geometry uses EPSG:3067. Weather is kept separately instead of duplicated on edges.

```text
backend/app/
  schemas/preprocessing.py
  geospatial/
    road_preprocessing.py
    forest_features.py
    population_preprocessing.py
    weather_preprocessing.py
    preprocessing_previews.py
  services/preprocessing_service.py
  api/routes/preprocessing.py
backend/tests/test_preprocessing.py
scripts/preprocess_data.py
data/scenarios/hannes_2025_preprocessing.config.json
data/processed/preprocessing/hannes_2025/<run_id>/
  roads/road_features.gpkg
  roads/road_features.geojson
  population/population_cells.gpkg
  population/population_cells.geojson
  weather/hannes_observations.csv
  weather/hannes_weather_summary.json
  run_report.json
data/results/
  preprocessing_report.json
  previews/preprocessing/<run_id>/
    road_tree_cover.png
    road_forest_height.png
    forest_height_availability.png
    population_cells.png
    hannes_weather_timeseries.png
```

The previews use actual source-derived values with road/study geometry, legends, units, reference years and source attribution. Missing height is visible, and the snow plot explicitly marks unavailable data. They are engineering verification outputs, not frontend features or risk maps. Scientific suitability remains limited by pixel-centre selection, overlapping buffers, source/reference-year differences, approximate physical references, sparse forestry height coverage, boundary population assumptions, one weather station and unknown gust direction. No exposure/hazard scoring, road closure, isolated-population or AI functionality has been added.

### Final Phase 4B verification and current generation

Current run: `96b556c1604e0bf068a16327`. Analytical/map exports are under `data/processed/preprocessing/hannes_2025/96b556c1604e0bf068a16327/`; the five inspected PNGs are under `data/results/previews/preprocessing/96b556c1604e0bf068a16327/`. Exact bytes/hashes are in the canonical report. Earlier complete generations are retained; only the current generation is referenced by the derived registry entries.

The final complete backend suite passed **121 tests**, including the original 101. Actual-data integration checks confirmed all 183 node identities and 368 `(u,v,key)` identities, exact preservation of every original population cell value, null missing heights, valid geometries and source-specific provenance. All **25 registered local files** match recorded SHA-256; all **31 registry entries** describe real acquired/derived data or honest real-source plans (14 validated, 11 downloaded source records, 6 pending optional entries). An identical rerun reused the generation and preserved manifest/report/output/preview bytes. Real-manifest status/report endpoints returned HTTP 200 without absolute filesystem paths; `preprocessing_ready` is true and `simulation_ready` remains false. The separate `data/results/preprocessing_verification.json` records these integration checks. No extra downloads, dependencies, frontend changes, commits or pushes were made.

## Phase 5: baseline network and accessibility foundation

Current generation: `7fa34963f82a12482d8ab912`, resolved dynamically from registered preprocessing inputs. The offline builder verifies required source hashes, active preprocessing status/provenance, all preprocessing exports/previews and the road/population/report hashes. It verifies sources again before publication. Original inputs remain unchanged. The baseline preserves integer node IDs, every original `(u,v,key)`, parallel roads, direction restrictions and source attributes, with original coordinates/geometry retained separately from metric analytical geometry. Topology is never reconstructed from geometric intersections.

### Actual topology and routing

| Measure | Actual result |
|---|---:|
| Nodes / directed keyed edges / physical references | 183 / 368 / 209 |
| Weak / strong components | 1 / 1 |
| Largest weak / strong component | 183 / 183 nodes |
| Isolates / directed zero-outdegree dead ends / self-loops | 0 / 0 / 0 |
| Nodes with exactly one distinct physical neighbour | 62 |
| Parallel directed endpoint pairs / additional edges | 2 / 2 |
| Identifiable one-way directed edges / unknown one-way attributes | 50 / 0 |
| Invalid metric lengths / unmapped edges / ambiguous physical references | 0 / 0 / 0 |
| Endpoint-derived edge geometries | 31 |
| Directed length / physical-reference length | 43,512.358835 m / 23,223.432885 m |

Total directed degree distribution is `{2: 63, 3: 15, 4: 37, 5: 1, 6: 62, 8: 5}`; degree counts directed parallel incidences. Physical references group compatible OSM IDs, endpoints and normalized geometry; OSM ID list ordering can differ between directions and is normalized for comparison. Same-direction duplicates are flagged ambiguous. Incompatible geometries/source identities cannot share a reference. Endpoint-derived lines and unverified surveyed-asset identity remain explicit limitations despite zero detected ambiguities.

Actual route verification: node `107669506` to `14096863932`, **1,568.190603 m over 23 selected directed edges**, with ordered keyed edge identities and matching geographic geometry. All 33,306 ordered distinct-node pairs are reachable within the present strongly connected graph. This is a baseline property, not evidence of safe passage or access to facilities. Synthetic isolated tests verify unreachable destinations, one-way restrictions and a shorter non-first parallel edge; no synthetic data enters the application registry.

### Actual population associations and conservation

Nearest-node distances use original metric GHSL cell centres and actual graph nodes, with deterministic tie handling. The 355 included cells preserve their full native-cell fractional population estimates and full polygons. An initial 250 m threshold was selected after observing the distance distribution. No connecting road/path is invented. Every association remains proximity-only with actual access unverified; unassociated cells retain their nearest candidate and measured distance.

| Maximum engineering distance | Associated / unassociated cells | Associated population | Unassociated population |
|---|---:|---:|---:|
| 100 m | 216 / 139 | 2349.447474882 | 685.613217579 |
| 250 m (initial default) | 320 / 35 | 2912.451371051 | 122.609321410 |
| 500 m | 354 / 1 | 3035.060692461 | 0.000000000 |

The one cell beyond 500 m has a genuine zero population estimate; it still remains unassociated. Full-cell included total is **3035.0606924612075**. Associated plus unassociated population has **zero floating-point delta**, within the declared absolute tolerance `1e-9` people. Every cell is counted once; multiple cells may associate with a node, without incident-edge double counting. The separate area-weighted comparison remains **2757.9847194246795**, assuming uniform within-cell population; it does not replace the primary counts.

Distance statistics (metres): min **4.141603**, p25 **46.721554**, median **83.650947**, mean **112.517707**, p75 **139.516115**, p90 **249.342302**, p95 **325.769601**, p99 **445.509938**, max **563.913748**. Histogram bins `[0,100)`, `[100,250)`, `[250,500)`, `[500,infinity)` contain **216, 104, 34, 1** cells. Thresholds are configurable engineering assumptions, not validated accessibility standards.

Component exports preserve weak/strong membership, population per component and each node's count of directed reachable other nodes. All associated population lies in the sole weak/strong component. All included population has uncertain actual network access, including accepted proximity associations. No facility access or affected/isolated population is calculated.

### Boundary and scientific limitations

The actual road-geometry envelope in EPSG:3067 is `[320219.946550, 6818158.967726, 322258.227366, 6819933.080121]`. The 1 km study-circle bounds are `[320256.173266, 6818182.408033, 322256.173266, 6820182.408033]`: the extract is neither the full municipality nor the complete circle's contextual network. Forty-eight directed geometries extend outside the circle. The original exact road-request polygon/filter is unavailable; the geometry envelope is explicitly a proxy.

The configurable 100 m distance band flags **42 potential boundary-adjacent nodes** near either the geometry-envelope boundary or circular study boundary. None is a verified external connection. The extract supports prototype graph/routing behavior only. Missing external alternatives can change distance, reachability and component interpretation; acquire a larger contextual network in a separately authorized phase. Baseline components, terminals or unassociated cells are not evidence of storm damage or isolated communities.

Other limitations remain: nearest-node association can miss nearer road interiors and actual access barriers; GHSL is modelled residential population for 2020, with boundary-cell overinclusion under the primary policy; original OSM acquisition filters are partly unknown; source years differ; the weather station is contextual and gust direction unknown; forest height is sparse; no verified facilities or observed road closures are available. There is no Phase 5 implementation blocker. These limitations prevent operational safety, historical-damage or failure-probability claims.

### Files, outputs, APIs and verification

Created: `backend/app/simulation/network_model.py`, `network_validation.py`; `backend/app/routing/baseline.py`; `backend/app/impact/population_association.py`; `backend/app/geospatial/network_previews.py`; `backend/app/schemas/network.py`; `backend/app/services/network_service.py`; `backend/app/api/routes/network.py`; `backend/tests/test_network.py`; `scripts/build_network_model.py`; `data/scenarios/hannes_2025_network.config.json`; `docs/EXPOSURE_MODEL.md`.

Updated for Phase 5: `AGENTS.md`, `README.md`, `backend/app/api/router.py`, `backend/app/main.py` (CORS GET/POST), `data/manifest.json` and this document. Existing uncommitted Phase 4B implementation is preserved. No frontend changes, new dependencies, downloads, commits or pushes.

```text
data/processed/network/hannes_2025/7fa34963f82a12482d8ab912/
  baseline.graphml
  physical_segment_mapping.json
  population_associations.gpkg
  population_associations.geojson
  baseline_components.json
  run_report.json
data/results/
  network_model_report.json
  network_model_verification.json
  previews/network/7fa34963f82a12482d8ab912/
    network_topology.png
    population_associations.png
    association_distances.png
    network_boundary.png
```

Exact output/preview hashes are in the report; six derived registry entries include the five analytical/map exports plus the canonical report, with parent checksums, preprocessing generation, configuration, code hashes, attribution and limitations. GeoPackage/GraphML analysis uses EPSG:3067; map/route geometry uses EPSG:4326. Complete staged generations publish before registration; unchanged reruns verify checksums and preserve bytes/timestamps. Registration follows the existing single-writer convention.

Available endpoints: `GET /api/v1/network/{status,summary,nodes,edges,population-associations}` and `POST /api/v1/network/route`. Response schemas appear in OpenAPI. Existing node IDs are required; distance-only routes report the actual selected keyed edges. Missing/stale data returns 503; unknown node 404; unreachable destination 409; invalid request 422. Feature collections support bounded pagination. HTTP never acquires or builds data, and exposes no absolute paths. Freshness checks use registry checksums and size/mtime; offline builds and integration checks rehash bytes. `preprocessing_ready` and `network_ready` are true; `simulation_ready` is false.

The complete backend suite passed **149 tests** (121 existing + 28 Phase 5) using `conda run -n cutoff python -m pytest backend/tests -v`. All **31 registered local files** pass SHA-256 checks. Actual GraphML round-trip, native population value/identity preservation, conservation, API/route responses, all four visually inspected previews and an unchanged no-write rerun are verified. `data/results/network_model_verification.json` records the independent checks. All 37 registry entries remain real-source records or honest pending plans.

[EXPOSURE_MODEL.md](EXPOSURE_MODEL.md) defines available wind/road/tree inputs and optional-height/null semantics, without a formula. The primary future model must work without height; an index is not a calibrated failure probability. Recommended next phase: explicitly approve an exposure-index specification/implementation with sensitivity and evidence-based validation, retaining all missing-data and boundary limitations. No scoring or hypothetical disruption is authorized by Phase 5. Stop here pending approval.


## Phase 6: explainable wind–vegetation exposure

Current generation: `6eade77e198951b028693803`. The versioned configuration is `data/scenarios/hannes_2025_exposure.config.json`, model `wind_vegetation_exposure` version `1.0.0`. Active inputs are resolved through the registry and upstream reports, never hardcoded generation IDs. All earlier real datasets and registry records are preserved.

### Formula and observed inputs

The primary bounded heuristic is `100 * min(max(observed_gust_mps / wind_reference_mps, 0), 1) * (mean_valid_tree_cover_percent / 100)`. Negative/nonfinite gusts, out-of-range cover and invalid references are rejected. Missing required inputs produce unavailable exposure with reasons; valid zeros remain valid. It is a relative wind–vegetation index, not road-failure/tree-fall probability, observed damage, closure, structural vulnerability or total storm hazard.

The default is a 50 m road buffer and 35 m/s normalization reference, both engineering assumptions. Real peak-event weather from FMI station 101118 is **20.4 m/s gust**, **11.0 m/s ordinary wind speed**, **337° ordinary direction**, at **2025-12-27 22:00 UTC / 2025-12-28 00:00 Europe/Helsinki**. Gust direction is unknown/null. The station is 5220.61 m from the study centre; all segments share the actual selected contextual observation without fabricated spatial variation. Historical observations are not historical forecasts. Missing snow is excluded from the formula.

Physical road geometry/length and all original keyed edge references come from validated OSM/preprocessed/network artifacts. Tree-cover means come from native Copernicus TCD 2018 buffer samples. Luke 2023 heights stay optional supporting evidence, excluded from the formula throughout the network, with valid dm already converted to metres. Mean/median/maximum, valid counts, coverage, source year and availability are preserved; missing heights are never filled or used to adjust scores. Source identifiers, geometry-origin flags, physical mappings and model version accompany every geographical result.

### Actual score distribution and physical lengths

Evaluated physical references: **209**; available scores: **209**; unavailable scores: **0**. This preserves all 368 associated directed keyed edges without double-counting opposite directions as physical exposure results. Mean index: **11.803694506**.

| Statistic | Actual index |
|---|---:|
| minimum | 0.000000000 |
| p10 | 3.164951909 |
| p25 | 6.940925553 |
| median | 11.739894180 |
| p75 | 15.784584718 |
| p90 | 19.299746820 |
| p95 | 20.973095034 |
| maximum | 45.301641337 |

Positive default peak scores define linear empirical tertiles at **8.860098522167487** and **14.87522077922078**. Zero/unavailable are separate; ties at boundaries remain in the lower class. All 288 timestamps and nine sensitivity comparisons reuse these exact boundaries. Constant-positive references use a uniform-positive class; all-zero references never manufacture upper classes. Collapsed quantiles may leave a class empty and are not adjusted for visual appearance.

| Relative class | Physical references | Physical length (m) |
|---|---:|---:|
| relative_lower | 69 | 5641.564111680 |
| relative_middle | 68 | 7536.543243659 |
| relative_upper | 68 | 9709.613586582 |
| valid_zero | 4 | 335.711943210 |

Class lengths sum to **23223.432885130 m**. Four valid-zero segments are distinct from unavailable scores. No population is used in the formula or counted as affected.

### Temporal results and actual sensitivity

The configured local Dec 27–28 event contains **288 actual gust timestamps**, from `2025-12-26T22:00:00Z` to `2025-12-28T21:50:00Z`, for **60,192 physical-segment rows**. There are **0 missing event gust values**. Observations are not interpolated; selected timestamps must exist inside the event period. All-missing event gusts cannot establish an observed peak reference and block publication. The wider three-day 432-observation/core-parameter source remains unchanged. Event mean-index values range from **1.215086199** to **11.803694506**; these are unweighted means across physical references, not regional area-weighted hazard estimates.

All nine engineering combinations use real previously prepared native buffer statistics and the same actual event peak. Classes are compared against fixed default peak boundaries, never new per-combination percentiles.

| Buffer (m) | Reference (m/s) | Mean | Median | Maximum | Changed classes vs default | Spearman rank consistency |
|---|---|---:|---:|---:|---:|---:|
| 25 | 25 | 11.643771 | 9.997907 | 64.300800 | 74 | 0.912230 |
| 25 | 35 | 8.316979 | 7.141362 | 45.929143 | 101 | 0.912230 |
| 25 | 45 | 6.468762 | 5.554393 | 35.722667 | 132 | 0.912230 |
| 50 | 25 | 16.525172 | 16.435852 | 63.422298 | 80 | 1.000000 |
| 50 | 35 | 11.803695 | 11.739894 | 45.301641 | 0 | 1.000000 |
| 50 | 45 | 9.180651 | 9.131029 | 35.234610 | 71 | 1.000000 |
| 100 | 25 | 20.008134 | 19.696966 | 48.383781 | 121 | 0.780375 |
| 100 | 35 | 14.291525 | 14.069262 | 34.559844 | 100 | 0.780375 |
| 100 | 45 | 11.115630 | 10.942759 | 26.879879 | 84 | 0.780375 |

Within a buffer, these observed gusts do not saturate any reference, so changing the reference rescales scores without changing ranks. Changing buffer alters measured vegetation associations and ranks; it is a material engineering assumption. Wider buffers do not make every individual segment more exposed (maximum scores can decrease). Defaults remain 50 m / 35 m/s; no parameter is selected to manufacture more upper-class roads. Reports also retain all percentiles, class counts/lengths and mean absolute score deltas.

### Missingness and scientific limitations

At the default buffer all **209** segments have valid tree samples, minimum valid fraction **1.0**, and **0** partially covered tree buffers. Height is **partial on 93**, **unavailable/null on 116**; the full-height evidence remains separate from the primary calculation. Required-input missingness remains an explicit unavailable result in the reusable engine and temporal format. The actual event has no unavailable primary scores.

No road closures, storm damage, failure probabilities, network disruptions, affected population, facilities, electricity outages or AI recommendations are inferred. Mixed years (TCD 2018, Luke 2023, OSM 2026, weather 2025), contextual station weather, unknown gust direction, native sampling/overlapping buffers, approximate physical references, endpoint-derived geometry and missing external network alternatives limit interpretation. No observed closure data exists for calibration. There is no Phase 6 implementation blocker; operational and historical-failure validation remain unavailable.

### Created/modified files and outputs

Created: `backend/app/schemas/exposure.py`; `backend/app/simulation/exposure_model.py`; `backend/app/simulation/exposure_validation.py`; `backend/app/services/exposure_service.py`; `backend/app/geospatial/exposure_previews.py`; `backend/app/api/routes/exposure.py`; `backend/tests/test_exposure.py`; `scripts/build_exposure_model.py`; `data/scenarios/hannes_2025_exposure.config.json`.

Modified: `AGENTS.md`, `README.md`, `backend/app/api/router.py`, `data/manifest.json`, `docs/EXPOSURE_MODEL.md` and this document. No frontend changes, dependencies, downloads, commits or pushes.

```text
data/processed/exposure/hannes_2025/6eade77e198951b028693803/
  road_exposure.gpkg
  road_exposure.geojson
  exposure_timeseries.csv
  exposure_summary.json
  exposure_sensitivity.json
  run_report.json
data/results/
  exposure_model_report.json
  exposure_model_verification.json
  previews/exposure/6eade77e198951b028693803/
    road_exposure_map.png
    exposure_distribution.png
    exposure_timeseries.png
    exposure_sensitivity.png
```

GeoPackage uses EPSG:3067; GeoJSON uses EPSG:4326 longitude/latitude. Physical map features contain nested directed-edge references; GeoPackage stores those lists as JSON text. The 17-digit CSV preserves fractional numerical values. All geographical previews use actual roads/results, actual study boundary, model version, weather timestamp, relative labels/units, attribution and explicit non-probability interpretation. Non-map figures include an actual study-context inset. All four final PNGs were visually inspected.

### Provenance, API, tests and reproduction

```sh
conda run -n cutoff python -m scripts.build_exposure_model
conda run -n cutoff python -m pytest backend/tests -v
```

Six new validated derived registry records represent the five data exports plus the canonical report. Provenance identifies real parents, shared preprocessing/network generations, configuration, code/output checksums, source metadata and the calculated heuristic interpretation. The builder verifies all required inputs and upstream artifacts, actual physical mappings, serialized geometry/formulas/weather timestamps/height nulls/class policies and conserved physical lengths before registering a complete generation. Unchanged valid reruns verify outputs and preserve bytes and timestamps; original source/preprocessed/baseline data is untouched. Interrupted publication can safely reuse byte-identical previews while preserving their actual freshness metadata. Existing single-writer atomic registry conventions apply.

Available read-only endpoints: `GET /api/v1/exposure/{status,summary,layers,timeseries,sensitivity}`. Summary/layers accept an explicit-offset ISO `timestamp`, defaulting to the actual peak. Time series serves aggregate stored summaries or one verified `physical_segment_id`. Layer/time-series pagination uses `offset=0`, `limit=500`, maximum 5000. Invalid/naive timestamps return 422; unavailable/off-grid/outside-event timestamps or unknown physical IDs return 404; missing/stale/invalid artifacts return 503. Responses include fixed reference boundaries and scientific limitations; no absolute paths. HTTP never acquires/builds data. First reads verify artifact SHA-256 and status uses validated registry hashes with size/mtime freshness.

The complete backend suite passed **201 tests** (149 existing + 52 Phase 6). Coverage includes formula/bounds, invalid/missing inputs, zero versus unavailable, height-independent scoring, actual timestamp selection, physical uniqueness/mappings, ties/constant/all-zero distributions, fixed temporal classes, sensitivity, length conservation, provenance, API behavior, integrity and no-write reproducibility. All **37 registered local files** match SHA-256; **43 registry entries** retain real-source metadata or honest pending plans. Independent verification confirms every earlier registry record and local file remains unchanged, all four previews are inspected, and the identical rerun preserves manifest/report/output/preview bytes and timestamps. See `data/results/exposure_model_verification.json`.

`preprocessing_ready=true`, `network_ready=true`, `exposure_ready=true`, `simulation_ready=false`. The [model specification](EXPOSURE_MODEL.md) documents the formula, engineering assumptions, fixed classes and limitations. Recommended next phase: explicitly approve transparent hypothetical physical-road disruption assumptions and before/after comparisons, separating simulated conditions from observations and accounting for network boundaries. Exposure classes must not be treated as calibrated failure probabilities. Stop after Phase 6 pending approval.

## Phase 8: population accessibility under saved scenario assumptions

The mandatory Phase 7 readiness gate passed **236 tests** before implementation. All **37 registered local files** match their SHA-256 checksums. The existing current-engine saved baseline `sim_0133cb3a45abb44392656faae9b3e14f` reconstructs its 183 original nodes and 368 directed edges from recorded sources without mutation, with one weak/strong component, 209 physical references and 33,306 reachable ordered distinct-node pairs. Scenario/simulation IDs, physical mappings, partitions, routing and defensive readiness are operational; no Phase 7 repair was needed.

Current real-data population impact: `impact_99900a227a6ae80f507770c06e032dbc`. Inputs are resolved through the registry and saved simulation provenance, not hardcoded output versions. Population associations must match the saved network generation and recorded GHSL source hash. Saved connectivity is recomputed and compared before joining cells. Raw, preprocessing, network, exposure, simulation and population-source bytes remain unchanged; the registry remains byte-identical.

| Primary full-cell category | Cells | Estimated population |
|---|---:|---:|
| Modelled accessibility retained | 320 | 2912.451371051371 |
| Population unassociated | 35 | 122.60932140983641 |
| Newly lost modelled accessibility | 0 | 0 |
| Baseline accessibility unavailable | 0 | 0 |
| Boundary-uncertain impact | 0 | 0 |
| Other unavailable | 0 | 0 |
| Total included | 355 | 3035.0606924612075 |

Both associated/unassociated and exclusive-category conservation differences are **zero**, within absolute tolerance **1e-9 estimated people**. Original fractional counts and 355 stable native cell IDs/geometries are preserved. Zero-population cells remain counted. The separate area-weighted sensitivity total remains **2757.9847194246795**, with its own conserved category table; weighting assumes uniform within-cell distribution. Summary category percentages explicitly use the included population denominator of the relevant table, with null percentages for a zero total.

This actual integration uses the existing no-disruption baseline and **no analytical reference nodes**. It therefore measures structural directed connectivity, not emergency-service access. No saved disruptive real-data exercise was present; none was manufactured to produce nonzero population impacts. Nonzero hypothetical fragmentation, directed-access loss, missing-node accounting, anchor behavior and boundary handling are covered by isolated synthetic fixtures only. A future explicit disruptive simulation can be analyzed through the same API without changing the method.

The existing 250 m proximity associations are engineering assumptions and never verify real access. Optional explicit reference nodes are analytical anchors, not hospitals, shelters or rescue bases. Outbound and inbound directions are separate; `both` requires each direction independently. With anchors, complete loss of all reachable anchors in a requested direction is a newly lost result; partial anchor loss and nearest-reference route-distance changes are separate indicators. Without anchors, any reduction in directed reachable road-node sets is structural loss. Weak connectivity or largest-component membership does not establish emergency assistance.

Boundary-uncertain newly lost results have potential boundary candidates in their scenario weak component. Every cell/component still retains external uncertainty even when no candidate exists. The 42 candidates are heuristic, not verified external connections. Categories describe hypothetical model consequences, not actual historically isolated residents or observed damage. No facility, demographic vulnerability, household, medical, resource, staffing or AI inference is implemented.

### Outputs and frontend/evidence contract

```text
data/results/impact/impact_99900a227a6ae80f507770c06e032dbc/
  request.json
  result.json
  summary.json
  population_impact.geojson
  components.json
  evidence.json
  population_impact_map.png
  artifacts.json
data/results/population_impact_verification.json
```

GeoJSON reuses original population polygons in EPSG:4326 and retains source IDs/year, native identity/inclusion/area-weighted counts, association details, baseline/scenario weak/strong component IDs, directional indicators, category reasons, uncertainty and evidence IDs. Original roads, scenario availability, study boundary and potential boundary nodes appear in the visually inspected real-data preview. No invented settlement/community boundaries or unavailable roads are shown. Component population totals are verified within separate weak/strong partitions; never add the two partitions together.

Evidence provides stable per-cell/component/summary identifiers, simulation/impact IDs, Python-calculated quantities, geographic/node references, real-source checksums, explicit scenario assumptions, missing-association reasons and limitations. The future AI operator is not implemented. The [population impact specification](POPULATION_IMPACT_MODEL.md) documents the complete calculation and handover.

Version fingerprints include normalized request/reference nodes/direction, model/helper code, saved simulation identity/result/manifest hashes and active population artifact identity/provenance. Staged outputs are validated before atomic directory publication. Identical requests preserve bytes/timestamps; failures publish no partial impact. Retrieval verifies all local artifact checksums. Like Phase 7, hypothetical/baseline impact results use per-generation checksum manifests rather than entering the real-source registry as observed impacts. All **43 existing registry records** and **37 registered local-file checksums** remain unchanged.

APIs preserve earlier contracts and add `GET /api/v1/impact/status`, `POST /api/v1/impact`, `GET /api/v1/impact/{impact_id}`, `/summary`, `/layers`. Creation accepts only an existing simulation ID, `full_cell` estimation, optional analytical anchor IDs, direction and model version. Layer pagination defaults to 500, maximum 5000. Unknown well-formed IDs return 404; invalid requests/anchors/IDs 422; incompatible simulation engine 409; missing/corrupt/inconsistent sources or outputs 503. No absolute paths, arbitrary population payloads, data acquisition or new preprocessing/simulation runs occur through impact creation.

Reproduce with:

```sh
conda run -n cutoff python -m scripts.build_population_impact sim_0133cb3a45abb44392656faae9b3e14f
conda run -n cutoff python -m pytest backend/tests -v
```

The complete suite passes **263 tests** (236 existing + 27 Phase 8), covering conservation, fractional/zero/missing population, stable IDs, no double counting, associated/unassociated/missing-node handling, baseline equivalence, directional anchors, structural fragmentation, boundary uncertainty, area weighting, distances, provenance, actual GeoJSON, deterministic persistence, corruption/atomic-failure handling, API validation and source/graph immutability. Independent verification is recorded in `data/results/population_impact_verification.json`.

Created: `backend/app/schemas/impact.py`, `backend/app/impact/population_impact.py`, `backend/app/services/impact_service.py`, `backend/app/geospatial/impact_previews.py`, `backend/app/api/routes/impact.py`, `backend/tests/test_impact.py`, `scripts/build_population_impact.py`, `docs/POPULATION_IMPACT_MODEL.md`. Updated: `AGENTS.md`, `README.md`, API router, this file and the simulation frontend-handover documentation. No prior code modules/artifact bytes, frontend files, dependency installations, downloads, commits or pushes are changed.

`impact_ready=true` and dedicated `simulation_ready=true` mean numerical defensive-exercise capability only. Existing earlier dataset/network/exposure readiness semantics remain compatible. Phase 8 is complete for the available real baseline. A nonzero real-data impact demonstration requires an explicitly supplied disruptive simulation and is intentionally not fabricated. Recommended next step: separately approve Phase 9 evidence-grounded preparedness support, keeping Python responsible for every calculation and retaining all population, association, reference and boundary uncertainty. Stop after Phase 8.

## Phase 9: local deterministic preparedness operator

Implementation is on branch **backend**. The mandatory readiness suite passed **263 tests** and all **37 registered local-file checksums** verified before implementation. Phase 8 cell evidence, conservation and saved simulation/source linkage were verified; no missing upstream function was silently replaced.

The operator performs local Python evidence aggregation and rules A–J with controlled description/rationale templates. **No generative AI, external/local LLM inference, API key, model download, new dependency or external data request** is used. Existing impact/simulation readers, safe paths, source checksums and atomic JSON persistence are reused. No real dataset registry entry or previously validated source file is rewritten. The new aggregate package references existing geography and preserves observed/published/computed/hypothetical/unknown distinctions without duplicating full cell geometry, the registry or raw weather data.

Actual executed baseline:

- Scenario: `hannes_2025`
- Simulation: `sim_0133cb3a45abb44392656faae9b3e14f`
- Impact: `impact_99900a227a6ae80f507770c06e032dbc`
- Evidence package: `evidence_625749f68c4ca7b1c3e868f4185b94a6`
- Plan: `plan_9dcafd40bd16d2b7e01c8db62db164b1`
- Execution mode: `local_deterministic_rules`, model/rule-set `1.0.0`
- Review: **draft**, revision **0**. No real-data review action or approval was performed automatically.

All 355 underlying Phase 8 cell evidence records are checked and aggregated into **nine records**: population, simulation, boundary, direction, route, environment, weather, facilities and limitations. Estimated included population remains **3035.0606924612075**, associated **2912.451371051371**, unassociated **122.60932140983641** in **35 cells**, with **zero newly lost modelled accessibility**. This is structural directed connectivity without reference anchors, not verified emergency-service access or real-world safety. The selected weather remains actual historical FMI observation, not forecast; ordinary direction and unknown gust direction stay distinct. The package retains 68 fixed-reference relative upper-class physical references and 116 unavailable-height references without using exposure to infer closures.

Actual recommendations, presented by exercise-review priority:

| Rule | Priority | Actual advisory finding |
|---|---|---|
| C | Medium | Verify local access, road coverage and association assumptions for 35 unassociated cells / estimated 122.61 people; no isolation/vulnerability claim. |
| D | Medium | Verify external routes and consider broader context; 42 potential boundary-adjacent nodes are unverified connections. |
| H | Medium | Obtain current verified emergency facility availability/readiness information; none is invented. |
| A | Informational | Continue monitoring/preparedness review; zero additional calculated structural-connectivity loss does not establish safety. |
| G | Informational | Consider environmental observations/review for 68 relative upper-class references; not failure probabilities or targeting advice. |
| I | Informational | Retain missing weather/height, mixed-year and contextual-station limitations. |
| J | Informational | GHSL/proximity methodology advisory; no individual demographic or medical inference. |

No high-priority accessibility-loss or route-loss recommendation is generated for the baseline. No route origin/destination was requested in the saved simulation, so route evidence is explicitly unavailable and rule F is not evaluated. Missing snow, unknown gust direction, partial forest-height evidence, facility readiness and boundary/population assumptions remain visible. There is no approved disruptive real-data exercise; disruptive rules are tested only with isolated synthetic fixtures. No nonzero impact, historical road closure, emergency resource quantity or urgent evacuation/deployment outcome is manufactured.

Outputs:

```text
data/results/preparedness/plan_9dcafd40bd16d2b7e01c8db62db164b1/
  plan.json
  evidence.json
  validation.json
  rules.json
  artifacts.json
data/results/preparedness_api_examples.json
data/results/preparedness_verification.json
docs/PREPAREDNESS_OPERATOR.md
docs/PHASE9_REPORT.md
```

The real plan has no `review.json` because no human review action was requested. Immutable plan generation and separate review state follow documented transitions/revision checks. Exercise approval requires explicit acknowledgement, authorises no actual emergency action and has no production authentication. Review metadata collects no reviewer name and is separate from source evidence; its local checksum chain is consistency checking, not an authenticated signature.

API handover: `GET /api/v1/preparedness/status`, `POST /api/v1/preparedness/plans`, `GET /api/v1/preparedness/plans/{plan_id}`, `/evidence`, and `POST .../{plan_id}/review`. Actual create/read/status/evidence requests returned HTTP 200; full executed examples are saved above. Requests accept only an existing impact and supported model/rule-set versions, never arbitrary metrics/keys/personal reviewer fields. Unknown IDs return 404, malformed requests 422, invalid review transitions/revisions or incompatible code 409, inconsistent/missing essential evidence 503. No absolute paths or runtime secrets are exposed. Frontend displays immutable plan content, evidence-linked recommendation cards, limitations/local-mode indicator and the separate effective `review.status`. No frontend changes are made.

The final complete suite passes **298 tests** (263 preserved + 35 new). Actual baseline generation and identical reruns succeeded with outbound socket connections blocked and inference credentials absent. All recommendation evidence references resolve; template recomputation rejects unsupported numbers/facility/resource claims, altered priorities/limitations, identity mismatch and automatic approval. Atomic failure/corruption, deterministic byte/mtime preservation, explicit review transitions and concurrent revision handling are tested. All 37 registered local files still verify and the real-source registry remains byte-identical. No commits or pushes are made.

`preparedness_ready=true` describes implemented local advisory capability only. Local processing does **not** establish GDPR compliance, universal anonymity, unrestricted infrastructure-publication safety or operational authorisation. Production privacy/security/authentication, verified facilities, field validation and authorised human emergency decisions remain outside this phase. [PREPAREDNESS_OPERATOR.md](PREPAREDNESS_OPERATOR.md) documents architecture, rules, priorities, templates, privacy/review semantics and API contracts. [PHASE9_REPORT.md](PHASE9_REPORT.md) includes every actual recommendation, rationale, stable rule/evidence ID, situation summary, executed API example and verification result. Phase 10 evidence/API handover prerequisites are implemented; its scope and approval are still required. Stop after Phase 9.

## Phase 10: approved public facilities, SafeHaven and truthful Galileo capabilities

Branch **backend** was verified before edits; uncommitted Phase 9 work and existing APIs/artifacts were preserved. The readiness gate passed **298 tests** and all **37 original registered local-file SHA-256 checksums**. No acquired facility catalog or supported receiver logs were initially present. The actual imported OSM graph's original mode/filter is unverified; SafeHaven explicitly reports `existing_road_network_permissions_unverified`, not verified walking or vehicle permissions.

### Exact source and acquisition approval

The user explicitly approved the proposed **LIPAS / University of Jyväskylä** query, within 1.5 km of the existing development centre, maximum 2 MB. Public read-only metadata was inspected first. [LIPAS API documentation](https://api.lipas.fi/v1/swagger-ui/index.html) and [provider terms](https://www.jyu.fi/fi/liikunta/yhteistyo/lipas-liikunnan-paikkatietojarjestelma/avoimet-rajapinnat-ja-ladattavat-lipas-aineistot) establish public GET access without authentication and **CC BY 4.0**; attribution is “LIPAS / University of Jyväskylä, CC BY 4.0.” The provider did not advertise exact response size. No API credentials are required.

```text
https://api.lipas.fi/v1/sports-places?closeToLon=23.645&closeToLat=61.465&closeToDistanceKm=1.5&fields=name,type.name,type.typeCode,lastModified,owner,location.coordinates.wgs84&lang=en&pageSize=100&page=1
```

Actual acquisition: **21,560 bytes**, **82 records**, one HTTP-200 page. Raw response SHA-256: `cbe0e6c313a8a2f85ec917d92bc15998aef9b7eeef55851da097238b33c8e460`. Original response and URL/retrieval-time/checksum sidecar are immutable under `data/raw/facilities/lipas/`. The queried point is the existing public study centre, not citizen location data. No restricted/private residential shelter data was requested. Pirkkala ArcGIS metadata was also inspected; its blank source-rights metadata/inconsistent layer access meant no dataset was acquired there.

Available published attributes are names, source IDs, type/code, owner, modification strings and WGS84 coordinates. No official emergency designation, current opening, readiness, shelter capacity or available space is established. Source modification strings lack timezone offsets and remain verbatim provenance; no timezone/reference instant is invented.

Selection retains **10 Municipality-owned indoor records** with published Gym/Gymnastics hall/Competition ice arena types. The 72 excluded outdoor/route/other-ownership records are logged; a route's published start-point coordinate is not silently turned into a building. Different source identities at the same point remain distinct. The immutable normalized catalog and selection report are under the versioned source-generation directory, dynamically recorded in registry provenance.

### Actual association and routing

At the configured **250 m** engineering threshold, **8 facilities associate** within the existing metric road-geometry envelope and **2 remain unmatched**. Every source facility and coordinate is preserved. Association uses the existing nearest-node utility in EPSG:3067, records distance/method/candidate boundary membership and retains `physical_access_verified=false`. An unmatched public listing is not discarded or moved. GeoJSON uses original EPSG:4326 point coordinates. No access/entrance road or extended routing graph is generated; a micrometre envelope tolerance only handles transformation noise.

All ten facilities are verified public-source listings with **unknown emergency designation, current opening, readiness and capacity**. There are **zero verified emergency destinations**. Schema checks require explicit evidence for known facts, official authority evidence for designation and timestamped validity for current status. Expired/future status is not treated as current. Ordinary public buildings are not automatically shelters or warming points.

Actual authority-assessment route:

- Existing baseline simulation: `sim_0133cb3a45abb44392656faae9b3e14f`.
- Analytical origin node: `107669506` (not a citizen coordinate).
- Public source facility: **Soljan lastentalo**, `facility_06d6d0c8ef6681716e29a507`, LIPAS ID **605474**, published type **Gymnastics hall**.
- Outbound baseline/scenario distance: **1289.649499556 m / 1289.649499556 m**, difference **0 m**.
- Inbound baseline/scenario distance: **1298.497677182 m / 1298.497677182 m**.

Different inbound/outbound distances preserve actual directed restrictions. Routes use existing selected keyed edge lengths/geometries and immutable baseline/scenario copies. No travel time, verified walking route, current physical passability or safety is inferred. `conditional_emergency_destination` requests return 409 because required current emergency evidence is absent; `authority_assessment` remains available. Unmatched/unreachable model results remain explicitly unavailable without claiming real-world impossibility. The existing 42 heuristic boundary candidates and limited-extract uncertainty are retained. There is no approved disruptive real-data exercise; such behavior is tested only with isolated fixtures.

### Galileo and local warning preview

No genuine receiver/device evidence or supported parser is present. Galileo participation is **unknown**, OSNMA evidence **unavailable**, independent backend verification **false**, authentication method/timestamp **null**. No fake GNSS/satellite measurements, cryptographic results or complete-position/jamming-immunity claims are made. [EUSPA OSNMA](https://www.euspa.europa.eu/galileo-osnma) describes navigation-message authentication and compatible receiver requirements; capability reporting here is not an implementation of that receiver stack.

Actual local warning preview: `preview_9e8d68f38a79b215b268125670504e09`, generated from the matching existing Phase 9 plan `plan_9dcafd40bd16d2b7e01c8db62db164b1` and baseline simulation. It is **CAP-style JSON subset, Exercise, Private, preview-only, not transmitted, not received from satellite, not official**. Severity/urgency/certainty are Unknown; area is null and no official authority/approval or affected community is fabricated. Historical weather time is context, not an invented alert transmission timestamp. No evacuation order, transport client, full CAP validation or EWSS compatibility/delivery is implemented. [EUSPA EWSS](https://www.euspa.europa.eu/galileo-ewss) is a separate satellite service, not this local preview.

### Outputs, API handover and verification

Current facility generation: `279a6d479f28c7845bd72c66`. Source and derived paths/checksums are dynamically resolved in the registry and verification report:

```text
data/raw/facilities/lipas/pirkkala_1500m_page_1.json
data/raw/facilities/lipas/pirkkala_1500m_page_1.source.json
data/processed/facilities/sources/<source_generation>/
  facilities.json
  selection.json
data/processed/facilities/hannes_2025/279a6d479f28c7845bd72c66/
  facilities.json
  associations.json
  facilities.geojson
  report.json
data/results/safehaven/
  public_facility_associations.png
  api_examples.json
  verification.json
  alerts/preview_9e8d68f38a79b215b268125670504e09/
    preview.json
    artifacts.json
```

Seven new real public-source/derived registry records are added: original response, retrieval metadata, normalized source, facility catalog, associations, GeoJSON and report. All **44 registered local files** verify (37 original + 7 new). Every prior registry record/file is unchanged. Real facility processing/normalization reruns preserve registry/output bytes and timestamps. Staged complete generations and atomic single-writer registration reuse existing conventions; no database is added. Source identities, missing fields, licensing, provenance and validation remain explicit.

APIs: `GET /api/v1/safehaven/{status,facilities,layers,galileo/status}`, `GET /api/v1/safehaven/facilities/{facility_id}`, `POST /api/v1/safehaven/{accessibility,route,alerts/preview}`. All eight valid real integration examples returned HTTP 200 and are saved in `api_examples.json`; OpenAPI exposes actual typed contracts. Frontend can display public source type, unknown designation/readiness/capacity, accepted/unmatched association, route comparison/geometry and unverified positioning/preview flags without fictional shelter markers. No frontend files are changed.

The final complete suite passes **323 tests** (298 preserved + 25 new). Tests cover schema/evidence/date/coordinate/capacity validation, conservative duplicates, association thresholds/unmatched coverage, directed/parallel routes, hypothetical loss and baseline immutability, missing sources/API errors, unsupported mode/coordinate handling, unknown Galileo/OSNMA, strict preview flags, offline real route/preview execution, deterministic processing and integrity. Actual local runtime routing/preview tests block outbound socket connections; no citizen coordinate input/history, raw location logging, inference or new telemetry is added. The real public-facility association map was visually inspected. Local processing does not establish GDPR compliance.

Created SafeHaven schema/model/services/routes/tests, acquisition/import commands, engineering preview helper and [SAFEHAVEN_MODEL.md](SAFEHAVEN_MODEL.md), [GALILEO_INTEGRATION.md](GALILEO_INTEGRATION.md), [PHASE10_REPORT.md](PHASE10_REPORT.md). Updated branch instructions, README, router, manifest and this document while preserving uncommitted Phase 9 work. No dependencies, frontend changes, commits, merges or pushes.

Separate readiness: facility schema/data/associations and authority-facing scenario accessibility/routing **true**; local warning preview **true**; verified emergency destinations **false**; receiver evidence/independent OSNMA/actual EWSS delivery **false**; **overall Phase 10 readiness false**. Remaining minimum work requires scoped approval and current official emergency-destination evidence, genuine documented receiver/hardware data and separately authorised delivery/operational infrastructure if desired. No full readiness is claimed solely because endpoints exist. Stop after Phase 10; do not proceed to Phase 11 automatically.


## Phase 11 integration verification

No datasets were acquired or registry records changed. All 44 registered local-file SHA-256 checksums and registry bytes were reverified; 95 captured prior immutable generated files retain hashes and modification times. The baseline scenario was exercised through 30 actual loopback HTTP requests, with zero population conservation difference and no newly lost accessibility. All 327 backend tests pass. Versioned examples and capability evidence are linked from [PHASE11_REPORT.md](PHASE11_REPORT.md).

The aggregate status separates backend baseline demonstration readiness from unavailable emergency-designation, genuine receiver, independent OSNMA and actual EWSS capabilities. No approved disruptive real-data scenario was supplied. Frontend rendering remains unverified. Existing historical phase reports retain their original results; the Phase 11 report describes the current handover. Stop after Phase 11.


## Phase 10B targeted evidence review

No additional dataset was downloaded or registered. Public municipal, wellbeing-county, rescue-authority and GNSS/EWSS documentation was reviewed as reference metadata, not converted into facility/receiver observations. No genuine supplied receiver file was found and no suitable licensed current Pirkkala emergency-destination dataset was established. Existing LIPAS provenance and unknown emergency/readiness/capacity facts remain unchanged. See [SAFEHAVEN_SOURCE_REVIEW.md](SAFEHAVEN_SOURCE_REVIEW.md) for exact URLs/licence findings and [PHASE10B_REPORT.md](PHASE10B_REPORT.md) for the full 327-test, 44-checksum and actual HTTP verification. Overall Phase 10 readiness remains false.


## Phase 13A genuine Sentinel-1 observations

The explicitly approved Sentinel-1A IW descending relative-orbit-153 VV/VH pair (17 and 29 December 2025) was acquired with exactly two corrected EPSG:32634 Process requests, both HTTP 200. Exact returned product identities were checked before each acquisition was accepted. Provider-reported total **1.0172526344831567 PU**, actual TIFF bytes **561,223**, original TAR/metadata/request/diagnostic artifacts retained. Polygon clipping preserves the original approved square after densified CRS transformation. All original raw bytes remain unchanged. No other pair was retrieved.

Local masked linear-power reprojection produces a common 200×200 EPSG:3067 grid; dB differences use 30,331 joint valid circular-AOI pixels (96.681754%). All 209 physical road references remain, 200 with radar samples and nine explicitly unavailable. No damage/closure inference, exposure-model change or post-event preparedness input. All **63 registered local-file checksums** verify, including the prior 44; 422 pre-existing data/result files and 50 prior registry records remain unchanged. Full suite **356 passed**; actual local HTTP verification passed 19 requests and seven PNGs were visually inspected. Sources are real Copernicus Sentinel observations; derived estimates/plots remain exploratory, not validated historical damage reconstruction. See [PHASE13A_REPORT.md](PHASE13A_REPORT.md) for exact identities, CRS bounds, hashes, masks, statistics and provenance, and [SENTINEL1_OBSERVATIONS.md](SENTINEL1_OBSERVATIONS.md) for API semantics.


## Final Phase 12 validation

No new data or Process requests. All 63 registered local-file checksums and 480 prior data/result file hashes/mtimes verify; registry bytes unchanged. Independent source-to-target Sentinel-1 recomputation and all corridor statistics match. Baseline/weather/exposure/satellite/simulation/impact/local draft/facility/route/Exercise workflows passed 104 actual loopback HTTP requests with external Python DNS/socket connections blocked and acquisition credentials disabled. Final suite 356 passed. No model/threshold change or newly approved disruptive scenario. See [PHASE12_REPORT.md](PHASE12_REPORT.md), [FINAL_PROJECT_FACTS.md](FINAL_PROJECT_FACTS.md) and [HANDOVER_INVENTORY.md](HANDOVER_INVENTORY.md) for the final state, provenance, limits and ignored reproducibility files.
