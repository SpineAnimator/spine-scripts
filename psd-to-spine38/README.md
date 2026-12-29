# PSD → Spine 3.8 service

This directory contains the browser client for the hosted PSD conversion service. The browser does **not** parse PSD/PSB data and does not load Photopea or `ag-psd`.

## Flow

1. Create an upload at `POST /api/uploads`.
2. Upload PSD/PSB in 2 MiB chunks to `PUT /api/uploads/{uploadId}/{part}`.
3. Queue conversion at `POST /api/uploads/{uploadId}/complete`.
4. Poll `GET /api/jobs/{jobId}` and download the ZIP from `GET /api/jobs/{jobId}/download`.

The service accepts PSD/PSB up to 90 MiB. Conversion is processed by the service's configured GitHub Actions runner or scheduled fallback. The browser only transfers bytes and receives the result.

## Integration

Import `convertPsd` from `./service-client.js`. It accepts a File, reports progress through `onProgress`, and resolves to `{ blob, jobId, status }`. The default API points to the existing Spine Animator PSD Worker. Do not place credentials in browser code.

## Local test

Run `node --test psd-to-spine38/service-client.test.js`. Tests use mocked HTTP responses and do not submit artwork to the live service.

A successful upload/queue response is not proof that conversion has completed. Offer the ZIP only after the job status becomes `succeeded`. On timeout, preserve the job ID so polling can resume without uploading again.
