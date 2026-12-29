# SYMBIOTYC Spine Scripts

## Status: cloud PSD service client + legacy source archive

This repository retains a historical SYMBIOTYC v7.54 ExtendScript source package under `photoshop/` for provenance and license preservation. It is **not an active tool**, is not part of the current Spine Animator architecture, and must not be executed, deployed, or used in production.

The active [Spine Animator PSD → Spine 3.8 tool](https://spineanimator.github.io/spine-scripts/) now uses the cloud PSD service client in `psd-to-spine38/`. The browser uploads PSD/PSB in chunks, polls a server-side job, and downloads the ZIP result. It does not parse PSD files in the browser and does not load `ag-psd` or Photopea.

No external-editor runtime, ExtendScript dependency, licensed editor runner, or source-execution CI workflow is part of the active SA pipeline.

## Archived source record

- Historical source: [PhotoshopToSpine v7.54](photoshop/PhotoshopToSpine_v7.54_SYMBIOTYC.jsx)
- Original source blob SHA-1: `f5e5b36ade492d7d0a526cd013699a9cb5340ed6`
- Original attribution: Esoteric Software, copyright 2012–2022.
- SYMBIOTYC modifications are not an official Esoteric Software release.
- The source retains its original BSD-style copyright, redistribution conditions, and disclaimer. Preserve these notices if the archive is redistributed.

The file's historical implementation details are not a supported feature contract. No runtime acceptance, export parity, or Spine Editor compatibility is claimed or planned for this archived source.

## Active pipeline boundary

The active browser parser is a separate implementation. Its supported PSD/PSB features, source metadata, limitations, and Spine Editor acceptance evidence must be documented and tested independently. Do not attribute browser-parser results to this archived JSX.

## Repository hygiene

- Preserve upstream attribution and license notices for archived material.
- Do not add user artwork, generated customer assets, credentials, or licensed Spine binaries.
- Do not restore an execution workflow for the archived source.

## PSD → Spine 3.8

[psd-to-spine38/](psd-to-spine38/) is a separate browser page, not part of the archive above and not yet verified with Photopea or Spine Editor.
