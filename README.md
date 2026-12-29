# Spine Scripts — Server-side PSD → Spine converter

This repository is the active home of the **Spine Scripts web application and server-side conversion service**.

## Product contract

1. A user opens the website and uploads a PSD/PSB file (desktop or mobile).
2. The website sends the original file to the server using an authenticated, size-limited upload API.
3. The server creates a conversion job, validates the file, and processes it outside the browser.
4. The converter exports a Spine project package (JSON, atlas, and images) and validates the output.
5. The website lets the user download the completed package and inspect job progress.

The browser is a thin upload/progress/download client. It must **not** parse PSD/PSB files or perform the conversion. The production path must not depend on iMac, Photoshop installed on a user's computer, Photopea running in an iframe, or the browser-side `ag-psd` parser.

## Repository layout

- `web/` — website UI and upload/job status/download client.
- `server/` — server-side upload API, job orchestration, validation, and result delivery.
- `converter/` — server-side PSD/PSB extraction and Spine package generation.
- `tests/` — unit, API, conversion-fixture, and end-to-end tests.
- `photoshop/` — historical ExtendScript source retained for provenance only; it is not the production converter.

## Conversion requirements

- Accept PSD and PSB from desktop and mobile browsers.
- Preserve visible layer hierarchy and stable layer names.
- Exclude hidden layers and hidden groups.
- Rasterize/merge masks, clipping masks, text, and supported layer effects in the server pipeline.
- Produce Spine JSON, atlas, and PNG images as a downloadable package.
- Keep uploads and generated assets private, temporary, and isolated by job ID.
- Enforce upload limits, file signature/version checks, timeouts, cleanup, and per-job status.
- Never put API keys, GitHub App private keys, or service credentials in browser code or Git history.
- Provide deterministic tests with PSD fixtures and validate the generated project with the supported Spine runtime/editor before claiming production compatibility.

## Deployment boundary

GitHub Pages may host only the static website. Conversion must run in a server-side worker/service with private temporary storage and a job queue. The frontend communicates with that service over HTTPS. A static GitHub Pages deployment alone cannot execute PSD conversion.

The implementation must prefer free-tier/self-hostable infrastructure and must not require a paid browser cloud. Provider-specific credentials are configured as server-side secrets only.

## Current migration status

The historical `psd-to-spine38/index.html` page is a browser/Photopea prototype, not the production architecture. It must not be treated as the active conversion backend. The migration to the server-side pipeline is in progress; do not claim the server converter is production-ready until upload → conversion → download has passed real PSD/PSB tests.

## Historical source

`photoshop/PhotoshopToSpine_v7.54_SYMBIOTYC.jsx` is retained as a historical source record with its original notices. It is not the repository's product definition and does not make this repository an archive.
