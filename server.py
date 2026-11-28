from __future__ import annotations

import os
import re
import uuid
import threading
import subprocess
from pathlib import Path
from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get("CLIP_DATA_DIR", ROOT / "data")).resolve()
DATA.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Stream Clips Backend")
JOBS: dict[str, dict] = {}
LOCK = threading.Lock()

# Initialer Schutz: nur bekannte Video-Plattformen erlauben.
ALLOWED_HOSTS = {
    "youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be",
    "twitch.tv", "www.twitch.tv", "clips.twitch.tv",
    "kick.com", "www.kick.com",
}


def validate_url(url: str) -> None:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or not host:
        raise ValueError("Bitte einen gültigen HTTPS-Link verwenden.")
    if host not in ALLOWED_HOSTS:
        raise ValueError("Unterstützt werden derzeit öffentliche YouTube-, Twitch- und Kick-Links.")
    if parsed.username or parsed.password:
        raise ValueError("Links mit eingebetteten Zugangsdaten werden nicht unterstützt.")


def run_download(job_id: str, url: str, quality: str) -> None:
    with LOCK:
        JOBS[job_id] = {"state": "downloading", "percent": 0, "file": "", "msg": ""}

    output_template = str(DATA / f"{job_id}.%(ext)s")
    format_selector = f"bv*[height<={quality}]+ba/b[height<={quality}]/b"
    command = [
        "yt-dlp",
        "--newline",
        "--no-playlist",
        "--no-part",
        "--restrict-filenames",
        "-f", format_selector,
        "--merge-output-format", "mp4",
        "--progress-template", "download:%(progress._percent_str)s",
        "-o", output_template,
        url,
    ]

    try:
        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        assert process.stdout is not None
        for line in process.stdout:
            match = re.search(r"(\d+(?:\.\d+)?)%", line)
            if match:
                with LOCK:
                    JOBS[job_id]["percent"] = min(99, int(float(match.group(1))))
        return_code = process.wait()
        if return_code != 0:
            raise RuntimeError("Der Stream konnte nicht geladen werden. Prüfe den Link und ob der Stream öffentlich verfügbar ist.")

        files = [
            p for p in DATA.glob(job_id + ".*")
            if p.is_file() and not p.name.endswith((".part", ".ytdl"))
        ]
        if not files:
            raise RuntimeError("Der Download wurde beendet, aber es wurde keine Videodatei gefunden.")

        # yt-dlp kann je nach Quelle unterschiedliche Endungen liefern.
        selected = max(files, key=lambda p: p.stat().st_size)
        with LOCK:
            JOBS[job_id].update(state="done", percent=100, file=selected.name)
    except Exception as exc:
        with LOCK:
            JOBS[job_id].update(state="error", msg=str(exc))


@app.get("/api/ping")
def ping():
    return {"ok": True}


@app.get("/api/start")
def start(
    url: str = Query(..., min_length=10, max_length=2048),
    q: str = Query("720"),
):
    try:
        validate_url(url)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)

    if q not in {"480", "720", "1080"}:
        q = "720"

    job_id = uuid.uuid4().hex
    with LOCK:
        JOBS[job_id] = {"state": "queued", "percent": 0, "file": "", "msg": ""}
    threading.Thread(target=run_download, args=(job_id, url, q), daemon=True).start()
    return {"id": job_id}


@app.get("/api/status")
def status(id: str = Query(..., min_length=32, max_length=32)):
    with LOCK:
        job = JOBS.get(id)
        if not job:
            raise HTTPException(status_code=404, detail="Download-Auftrag nicht gefunden.")
        return dict(job)


@app.get("/api/file/{filename}")
def get_file(filename: str):
    # Keine Pfadbestandteile zulassen.
    if not re.fullmatch(r"[a-f0-9]{32}\.[A-Za-z0-9]+", filename):
        raise HTTPException(status_code=400, detail="Ungültiger Dateiname.")
    path = (DATA / filename).resolve()
    if path.parent != DATA or not path.is_file():
        raise HTTPException(status_code=404, detail="Videodatei nicht gefunden.")
    media_type = "video/mp4" if path.suffix.lower() == ".mp4" else "video/webm"
    return FileResponse(path, media_type=media_type)


# Website und API laufen unter derselben Domain.
app.mount("/", StaticFiles(directory=ROOT, html=True), name="website")
