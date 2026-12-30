# SYMBIOTYC Spine Scripts

## Active server-side PSD → Spine source converter

This repository is an **active website and server-side conversion service**. It is not an archived repository.

The service accepts PSD/PSB uploads, processes them on the server, and produces a source package for the SA 2Spine Agent. Conversion and animation authoring are separate stages.

### Converter responsibility

The converter must:

1. Accept and validate a PSD/PSB upload.
2. Extract visible layer rasters as PNG files and preserve source hierarchy, names, visibility, bounds, opacity, and relevant metadata.
3. Build a Spine 4.3 source `skeleton.json` with the corresponding attachment/slot structure.
4. Store raster assets under `images/**`.
5. Validate JSON references, PNG integrity and dimensions, and produce a source manifest with source hash and diagnostics.
6. Hand the verified source package to the SA 2Spine Agent pipeline.

The converter **must not** create animation clips, keyframes, timelines, motion plans, IK animation, animation previews, or final animated Spine projects. The PSD is a static source; PSD animation is not required.

### SA 2Spine Agent responsibility

The SA 2Spine Agent owns the downstream creative pipeline: analyze the source character, plan motion, build the rig as needed, author Spine animations, run structural and visual checks, and produce the final animated Spine deliverables.

The handoff package is source data only:

```text
source-bundle/
├── skeleton.json
├── images/
│   ├── layer_000.png
│   └── ...
└── manifest.json
```

The manifest records the source PSD hash, dimensions, layer inventory, asset hashes, converter version, and validation results. It must not claim that animation has been generated.

### Processing and deployment

- PSD/PSB parsing and rasterization run on server infrastructure, not in the browser.
- The browser uploads the source file and displays job status/results; it is not the conversion engine.
- The converter returns or stores the verified source bundle and submits it to the SA 2Spine Agent through the agreed job/queue contract.
- Retries must be idempotent per conversion job; an uncertain Agent submission must be reconciled before resubmission.
- Do not require Adobe APIs, Photoshop automation, or `ag-psd` in the server converter.
- Raster assets are PNG. Do not introduce SVG or PSD-to-SVG intermediates.

### Acceptance gates

**Converter gate**
- Real PSD/PSB fixture processed on the server.
- Stable source SHA-256 and deterministic manifest.
- Layer hierarchy, visibility, bounds, names, and PNG references validated.
- Every referenced PNG exists, decodes, and has the expected dimensions.
- Output contains only the Spine source JSON, PNG assets, and manifest.
- No animation clips or timeline keys are created by the converter.

**Agent gate**
- SA 2Spine Agent acknowledges the exact source-bundle ID/hash.
- Agent run ID and stage receipts are recorded.
- Animation inventory and generated Spine JSON/assets are validated independently.
- Final animated project is tested in the licensed Spine Editor version required by the project.

A passing converter test is not proof that the Agent authored an animation. A passing Agent JSON check is not proof of native Editor roundtrip or visual quality.

## Historical ExtendScript source

The `photoshop/` directory retains the historical SYMBIOTYC v7.54 ExtendScript source for provenance and license preservation only. That legacy file is not the active runtime and must not be executed or deployed by the server converter.

- Historical source: [PhotoshopToSpine v7.54](photoshop/PhotoshopToSpine_v7.54_SYMBIOTYC.jsx)
- Original source blob SHA-1: `f5e5b36ade492d7d0a526cd013699a9cb5340ed6`
- Original attribution: Esoteric Software, copyright 2012–2022.
- SYMBIOTYC modifications are not an official Esoteric Software release.
- Preserve the source's original BSD-style copyright, redistribution conditions, and disclaimer when redistributing the archive.

## Related tools

- `psd-to-spine38/` is a separate legacy/browser page and is not the server-side PSD 4.3 conversion contract described above.
