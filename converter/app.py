from __future__ import annotations
import os
import shutil
import tempfile
from pathlib import Path
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask
from psd_to_spine import convert_psd, make_archive

app = FastAPI(title="Spine Scripts PSD Layer Converter", version="1.0.0")
origins = [item.strip() for item in os.getenv("CORS_ORIGINS", "*").split(",") if item.strip()]
app.add_middleware(
    CORSMiddleware, allow_origins=origins, allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"], allow_headers=["*"]
)
MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(90 * 1024 * 1024)))
JOB_ROOT = Path(os.getenv("JOB_ROOT", "/tmp/spine-psd-jobs"))
JOB_ROOT.mkdir(parents=True, exist_ok=True)

@app.get("/health")
def health():
    return {"ok": True, "service": "spine-scripts-psd-converter", "parser": "psd-tools"}

@app.post("/api/convert")
async def convert(file: UploadFile = File(...)):
    filename = Path(file.filename or "upload.psd").name
    if Path(filename).suffix.lower() not in {".psd", ".psb"}:
        raise HTTPException(415, "Only PSD and PSB files are accepted")
    job_dir = Path(tempfile.mkdtemp(prefix="job-", dir=JOB_ROOT))
    source, package, archive = job_dir / filename, job_dir / "package", job_dir / "result.zip"
    try:
        total = 0
        with source.open("wb") as output:
            while chunk := await file.read(1024 * 1024):
                total += len(chunk)
                if total > MAX_UPLOAD_BYTES:
                    raise HTTPException(413, "PSD/PSB exceeds upload limit")
                output.write(chunk)
        if total < 26:
            raise HTTPException(400, "File is empty or truncated")
        try:
            convert_psd(source, package)
            make_archive(package, archive)
        except Exception as exc:
            raise HTTPException(422, f"PSD export failed: {type(exc).__name__}: {exc}") from exc
        return FileResponse(
            archive, media_type="application/zip",
            filename=f"{Path(filename).stem}-spine.zip",
            background=BackgroundTask(shutil.rmtree, job_dir, ignore_errors=True)
        )
    except Exception:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise
    finally:
        await file.close()
