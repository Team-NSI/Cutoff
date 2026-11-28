# NSI header logo variants

- `nsi-satellite-orbit-logo.png`: supplied original, unchanged, with black background.
- `nsi-logo-transparent.png`: full-colour transparent derivative used on the landing header.
- `nsi-logo-silver-blue.png`: cool silver/blue transparent derivative used on the workspace header, including the transition.

The derivatives were edited using the built-in ImageGen tool, not supplied as new official artwork. The original is retained for attribution and comparison. Their alpha backgrounds allow the actual header colour to show through. Header image boxes are 80 × 42 px on desktop and 64 × 36 px below the existing 900 px breakpoint; `object-fit: contain` preserves image proportions. No map, animation or API behavior changes.

## Image editing prompts

Both first-pass edits used this shared prompt, with the suffix below for each variant:

> Use case: background-extraction. Edit target: the supplied official Team NSI logo. Preserve the exact NSI letter shapes, slanted lettering, orbit geometry, satellite design and relative placement. This is an existing official logo, not a redesign. Remove the solid black background everywhere including between the letters, orbit and satellite, replacing it with genuine alpha transparency, NOT a checkerboard or simulated transparency. Trim excess blank margins around the complete logo with a small transparent safe margin. Landscape asset with the full mark visible, no cropping of the orbit or satellite. No added text, panels or frame. Intended to sit on both near-black #070b0e and charcoal #0c1216 application headers.

Full-colour suffix:

> Preserve original metallic silver/white NSI lettering, original blue satellite panels and original blue/cyan and orange orbit colours. Change only the background and surrounding empty margin.

Silver-blue suffix:

> Produce a restrained cool-colour variant for a European space technology interface. Keep metallic silver/white NSI lettering. Keep satellite and orbit geometry identical; change the orange portion of the orbit to subtle ice-blue/silver, keep blue panels and cyan-blue orbit highlights. No black background, no new elements, no excessive glow.

The final cleanup prompt was applied to each first-pass derivative with `transparent_background: true`. The `{palette}` substitution was `silver NSI lettering, blue satellite panels, cyan/blue and orange orbit` for full colour, and `silver NSI lettering, blue satellite panels, cyan/blue and ice-silver orbit` for silver-blue:

> Edit this existing NSI logo cutout. Preserve the exact logo, satellite, orbit shapes and {palette}. Repair ONLY the bad transparency extraction: remove ALL stray white speckles, grey texture, colored noise, aura, flare rays, and granular haloes in the empty regions around and BETWEEN the lettering and orbit. Those areas must be completely clear alpha=0. The logo must have crisp smooth antialiased edges with NO white fringe. Retain metallic letter interiors and solid satellite/orbit shapes. Do not add shadows, glows, texture or any background. Use clean vector-like cutout contours while retaining the logo's metallic rendering. Transparent PNG intended for a near-black charcoal app header. Full mark centred with a narrow safe margin, landscape image.
