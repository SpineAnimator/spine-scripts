# Spine Scripts

**Status: active server-side PSD/PSB → Spine conversion service.**

The website at [spineanimator.github.io/spine-scripts](https://spineanimator.github.io/spine-scripts/) is a thin upload/download client. PSD parsing and export run on a Linux server, not in the browser.

## Conversion pipeline

1. Receive PSD/PSB through the upload UI or \`POST /api/convert\`.
2. Read each visible raster layer's own RGBA pixels with \`psd-tools\`.
3. Save each layer as a separate PNG under \`images/\`; export pixel masks separately under \`masks/\`.
4. Write Spine 3.8 JSON with canvas-relative coordinates, layer dimensions, slots, bones, skins and opacity.
5. Add \`layers_manifest.json\` with hierarchy, source bounds, visibility, opacity, blend mode, mask/effect flags and exported filenames.
6. Return a ZIP containing the JSON and image folders.

## Runtime and exclusions

Python 3.12, psd-tools, Pillow and FastAPI. No Adobe API, \`ag-psd\`, Photopea, GIMP, ImageMagick, Photoshop or iMac.

The exporter does not flatten, filter, composite, crop alpha or bake layer effects. See [converter/README.md](converter/README.md) for supported layer data and known PSD limitations.

## Run the API

\`\`\`bash
pip install -r converter/requirements.txt
uvicorn app:app --app-dir converter --host 0.0.0.0 --port 8080
\`\`\`

The frontend calls \`/api/convert\` on the same origin by default. When the API is hosted separately, set \`window.SPINE_CONVERTER_API\` before \`service-client.js\` to the API origin and configure \`CORS_ORIGINS\`.

## Archived source record

The historical SYMBIOTYC v7.54 ExtendScript source package under \`photoshop/\` is retained only for provenance and license preservation. It is not used by the active converter. Preserve its original BSD-style copyright and redistribution notices if redistributing the archive.
