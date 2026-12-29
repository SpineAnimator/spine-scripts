# Cloud PSD/PSB layer extraction client

The browser client sends PSD/PSB bytes to the existing Spine Animator Worker. It does not parse PSD/PSB in the browser and does not load Photopea or `ag-psd`.

## Flow

1. Create an upload at `POST /api/uploads`.
2. Upload PSD/PSB in 2 MiB chunks to `PUT /api/uploads/{uploadId}/{part}`.
3. Queue extraction at `POST /api/uploads/{uploadId}/complete`.
4. Poll `GET /api/jobs/{jobId}` and download the ZIP from `GET /api/jobs/{jobId}/download`.

The service accepts PSD/PSB up to 90 MiB. The existing GitHub Actions worker uses ImageMagick to extract a composite preview, transparent PNG layers, and `layers_manifest.json`.

**Important:** the current worker output is a layer-extraction archive, not a finished Spine 3.8 `.json` + `images/` package. Native Spine package generation and Spine Editor validation remain separate unfinished work.

## Integration and tests

Import `convertPsd` from `./service-client.js`. It accepts a File, reports progress through `onProgress`, and resolves to `{ blob, jobId, status }`. The default API points to the existing PSD Worker. No credentials are embedded in the browser.

Run `node --test psd-to-spine38/service-client.test.js` for mocked HTTP-flow tests.
