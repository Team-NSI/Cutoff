# Dataset sources and acquisition

Inspected and acquired on 2026-11-28. This file reports actual local results separately from implemented acquisition tools. No hazard scores, emergency impacts, population consequences, or scenario simulation results have been computed.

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
| Facilities, electricity, Digiroad, Sentinel-1/2, historical outages | Pending, optional | No corresponding local dataset acquired |

The registry provisionally marks roads, historical weather, tree cover and population as required for the intended combined analysis. These required inputs are now locally available. This is a development availability checklist, not an agreed scientific completeness criterion. Luke and other sources are optional until scenario design establishes their necessity. Missing required entries are reported by the API. `simulation_ready` remains false: no complete simulation pipeline has been implemented. Galileo OSNMA/EWSS demonstrations are deferred and are not operational integrations.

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

There are 24 registry entries: **7 validated representations, 11 downloaded source-evidence records, and 6 optional pending sources**. All required local inputs are available. The API's `ready_for_analysis` denotes only this declared-input checklist; `simulation_ready` is explicitly **false**. No simulation, hazard scoring, population isolation or AI implementation has been added. Luke's valid-height gaps, baseline year differences, contemporary OSM and missing FMI snow observations remain explicit limitations.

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
