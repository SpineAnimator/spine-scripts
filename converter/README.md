# Server-side PSD/PSB layer export to Spine 3.8

Extracts each visible raster layer as its own PNG and writes a Spine 3.8 JSON skeleton plus ZIP. It does not edit, flatten, filter, composite, crop alpha or apply effects to PSD layers.

## Runtime
Python 3.12, psd-tools, Pillow, FastAPI. No Adobe API, ag-psd, Photopea, GIMP, ImageMagick, Photoshop or iMac.

## Ubuntu
\`\`\`bash
sudo apt-get update && sudo apt-get install -y python3 python3-venv
python3 -m venv .venv && . .venv/bin/activate
pip install -r converter/requirements.txt
python converter/psd_to_spine.py character.psd --output ./out
uvicorn app:app --app-dir converter --host 0.0.0.0 --port 8080
\`\`\`

Health: GET /health. Upload: POST /api/convert with multipart field file. ZIP contains the Spine JSON, images/*.png and layers_manifest.json.

## Layer tags
- Group [bone] or [bone: torso] creates a Spine bone.
- Layer [slot] or [slot: face] sets the slot name.
- Layer [skin] or [skin: damaged] sets the Spine skin.
- [ignore] excludes a layer/group.
- Hidden layers and hidden parent groups are excluded.

The skeleton origin is the PSD canvas center. Source PNG alpha is preserved. Layer and ancestor opacity is represented as slot alpha. Complete source coordinates and layer metadata are in layers_manifest.json.

## Known compatibility limits
This first exporter handles raster layer pixels and group hierarchy. It does not bake layer effects, adjustment layers, clipping-mask appearance, vector shapes, text rendering or Smart Objects. Test output in Spine Editor 3.8.99 before production.
Tests: cd converter && python -m unittest discover -s . -p 'test_*.py' -v
