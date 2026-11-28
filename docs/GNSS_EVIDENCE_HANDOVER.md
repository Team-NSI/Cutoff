# Genuine receiver evidence handover

Phase 10B local audit (28 November 2026) found no receiver observation file in repository data or supplied attachment filenames. No parser is implemented until a genuine supplied file and its format have been inspected. Existing `/api/v1/safehaven/galileo/status` remains the truthful unknown/unavailable contract.

## What to provide

Use a Galileo-capable Android device with a documented GNSSLogger version, or an existing receiver with its vendor protocol manual. Record a short stationary session in a suitable public outdoor location with permission. Provide an actual exported `gnss_log_*.txt` (filename may vary), its field headers, logger version, Android version, nonunique device model/receiver firmware, UTC session interval and confirmation that the observations are genuine. Do not provide serial numbers, account identifiers, home/work coordinates or a movement history. A screenshot or a latitude/longitude alone cannot establish receiver participation.

For GNSSLogger, enable satellite **Status** logging as well as raw measurements where available. Preserve the real headers and observed rows, without filling missing values. If your version has no Status records or UsedInFix field, supply the actual export anyway and describe the limitation; fix usage must remain unknown. A short consented header-plus-Status/Raw excerpt can exclude Fix coordinates, inertial sensors and identifiers. Keep the complete original privately; record a checksum of the supplied excerpt and its redaction description rather than pretending it is the original file. No installation or acquisition is performed by this project phase.

[Google's logging format](https://github.com/google/gps-measurement-tools/blob/master/LOGGING_FORMAT.md) documents `Status` with UnixTimeMillis, ConstellationType, Svid, carrier frequency, C/N0 and UsedInFix; `Raw` has signal measurements. Status time derives from the most recent GPS_PROVIDER fix and can be blank when no recent fix exists. Missing time must remain unknown. Raw measurements alone do not establish fix usage. Export versions differ: the parser must map supplied headers, never assume positional columns from this document. These are required input descriptions, not fabricated observations.

[Android GnssStatus](https://developer.android.com/reference/android/location/GnssStatus) identifies Galileo with constellation value 6. Its usedInFix flag reports whether that satellite's fresh data participated in the latest position solution. Keep receiver-reported satellite detection, signal measurements and use in a fix separate. Count unique constellation/SVID pairs separately from signals/frequencies; never treat a multi-frequency signal count as a satellite count. Signal strength is not authentication.

## Local ingestion design after a genuine file is supplied

1. Inspect the file, version and documentation before writing its parser. Enforce an explicit bounded local file input; no upload endpoint, network fetch or automatic directory watcher.
2. Hash supplied bytes, validate headers, row lengths, numeric finiteness, timestamps, constellation/SVID semantics and flag values against that documented version. Reject malformed/unsupported files with a precise error. Preserve missing values and out-of-order/duplicate observations explicitly.
3. Produce a minimal separate evidence summary: source checksum, format/version, supplied session interval and its provenance, redaction description, observed Galileo identifiers, distinct-satellite counts, receiver-reported fix participation (true/false/unknown), measurement units/coverage and limitations. Do not retain coordinates, Fix rows, device identifiers or personal location histories in application artifacts/API responses.
4. Preserve the original privately; never rewrite it or register a redacted excerpt as an unmodified original. Store no application evidence until consent and minimisation are established. Hashes establish byte integrity, not authenticity of a device's assertions.
5. Test the genuine file locally, plus isolated malformed fixtures. Only then extend the strict Galileo schema and service and connect aggregate status to the validated evidence. Preserve existing fields and unavailable behavior for missing/invalid evidence. No public arbitrary success-assertion input.

This is a prepared ingestion design, **not an executable parser**. Supported application receiver inputs remain empty until this inspection gate is satisfied.

## OSNMA evidence requirements

[The official GSC description](https://www.gsc-europa.eu/galileo/services/galileo-open-service-navigation-message-authentication-osnma) requires compatible navigation-message processing, cryptography, time synchronisation and protected trusted key material. Galileo detection or fix use does not demonstrate any of those. For receiver-reported authentication, supply the exact receiver model/firmware, vendor protocol/version, timestamped satellite/message-specific authentication output, status-code definitions, validity conditions and any documented failure result. Generic GNSSLogger Nav status is not automatically an OSNMA authentication result.

| Evidence | Permitted interpretation |
| --- | --- |
| Galileo Status/Raw observation | Receiver-reported detection/measurement; fix use only from explicit supported flag |
| Supported used-in-fix flag | Receiver-reported Galileo contribution to a particular fix |
| Documented receiver OSNMA success | Receiver-reported navigation authentication, not independent backend verification |
| Documented receiver failure | Reported failure only for that supported observation; not inferred from missing data |
| No compatible authentication record | Authentication unavailable, not failed |
| Independent verifier | Requires separately approved implementation, validated navigation bytes, trust material, timing and tests; currently absent |

Navigation-message authentication does not authenticate the complete computed position or establish jamming immunity. No receiver stack or cryptographic dependency was installed. Current method/timestamp remain null, participation unknown and OSNMA unavailable.
