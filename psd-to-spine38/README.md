# PSD/PSB → Spine 3.8 website

This page is a thin browser upload/download client. It does not parse PSD data locally. It posts the selected PSD/PSB to the server API at \`POST /api/convert\`, then downloads the returned ZIP.

## API URL

By default the page calls the same-origin path \`/api/convert\`. If the API is hosted on a separate origin, define \`window.SPINE_CONVERTER_API = "https://your-api-host"\` before loading \`service-client.js\`. Configure the server's \`CORS_ORIGINS\` to include the site origin.

## Output ZIP

- \`<document>.json\`: Spine 3.8 skeleton, bones, slots, skins and region attachments.
- \`images/*.png\`: individual visible raster layer pixels with original per-pixel alpha.
- \`masks/*.png\`: pixel masks exported as independent files.
- \`layers_manifest.json\`: original layer names and hierarchy, positions, dimensions, visibility, opacity, blend modes, masks, effects, clipping flags and image mappings.

The exporter intentionally does not flatten, filter, composite, crop alpha, rasterize effects or apply layer opacity into PNG pixels. Opacity is represented in Spine slot alpha.

## Limitations

Text, shape, smart-object and adjustment layers may not expose independent raster pixels through \`topil()\`; these are listed as skipped in the manifest. Photoshop layer effects, vector-mask rendering and clipping relationships are not baked into exported images. The resulting JSON must be validated in the target Spine Editor version before production use.
