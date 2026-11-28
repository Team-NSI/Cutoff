"""Bounded, cached provider reads. Only acquisition CLIs call this module."""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time
import xml.etree.ElementTree as ET

import requests


class CachedHTTP:
    def __init__(self, directory: Path):
        self.directory = directory
        directory.mkdir(parents=True, exist_ok=True)

    def get(self, url: str, params=None, *, filename: str | None = None) -> bytes:
        prepared = requests.Request("GET", url, params=params).prepare().url
        name = filename or hashlib.sha256(prepared.encode()).hexdigest() + ".xml"
        destination = self.directory / name
        if destination.is_file():
            content = destination.read_bytes()
            self._check(content)
            return content
        for attempt in range(2):
            try:
                response = requests.get(url, params=params, timeout=(10, 30))
                response.raise_for_status()
                self._check(response.content)
                destination.write_bytes(response.content)
                destination.with_suffix(destination.suffix + ".request.json").write_text(json.dumps({
                    "url": response.url, "retrieved_at": datetime.now(timezone.utc).isoformat(),
                    "sha256": hashlib.sha256(response.content).hexdigest(),
                }, indent=2) + "\n")
                return response.content
            except requests.RequestException:
                if attempt:
                    raise
                time.sleep(1)
        raise RuntimeError("Unreachable")

    @staticmethod
    def _check(content: bytes):
        root = ET.fromstring(content)
        if root.tag.endswith("ExceptionReport"):
            raise ValueError("Provider returned a WFS exception; see provider documentation")


def download_binary(url: str, destination: Path, max_bytes=32 * 1024 * 1024):
    """Cache a bounded regional provider archive without overwriting its bytes."""
    from backend.app.geospatial.raster_io import verify_url, sha256
    verify_url(url)
    sidecar = destination.with_suffix(destination.suffix + ".source.json")
    if destination.exists():
        if destination.stat().st_size > max_bytes:
            raise ValueError("Existing archive exceeds the limited regional download budget")
        if sidecar.exists():
            recorded = json.loads(sidecar.read_text())
            if recorded["url"] != url or sha256(destination) != recorded["sha256"]:
                raise ValueError("Cached regional archive failed integrity verification")
        else:
            sidecar.write_text(json.dumps({"url": url, "sha256": sha256(destination),
                "retrieved_at": None, "verified_at": datetime.now(timezone.utc).isoformat(),
                "origin": "Pre-existing regional archive, checked locally; retrieval instant unknown"}, indent=2) + "\n")
        return destination
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".part")
    try:
        for attempt in range(2):
            try:
                with requests.get(url, timeout=(10, 30), stream=True) as response:
                    response.raise_for_status()
                    if int(response.headers.get("Content-Length", "0")) > max_bytes:
                        raise ValueError("Archive exceeds the limited regional download budget")
                    size = 0
                    started = time.monotonic()
                    with temporary.open("wb") as handle:
                        for chunk in response.iter_content(65536):
                            size += len(chunk)
                            if size > max_bytes or time.monotonic() - started > 90:
                                raise ValueError("Regional archive download budget exceeded")
                            handle.write(chunk)
                temporary.replace(destination)
                sidecar.write_text(json.dumps({"url": url, "sha256": sha256(destination),
                    "retrieved_at": datetime.now(timezone.utc).isoformat()}, indent=2) + "\n")
                return destination
            except requests.RequestException:
                if attempt:
                    raise
    finally:
        temporary.unlink(missing_ok=True)


def copy_preserving(source: Path, destination: Path):
    """Import an original without replacing different existing bytes."""
    import shutil
    from backend.app.geospatial.raster_io import sha256
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        if source.stat().st_size != destination.stat().st_size or sha256(source) != sha256(destination):
            raise ValueError("Existing destination differs; refusing to overwrite data")
    else:
        shutil.copy2(source, destination)
