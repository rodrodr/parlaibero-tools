"""Read-only client for the Harvard Dataverse API (metadata, citation and file downloads).

Nothing here writes to Dataverse: every call is a GET. When Dataverse does not answer, or answers with
something that is not the data (its status page, a damaged file), the same call is served from the mirror
(mirror.py), which holds the same files with the same checksums.
"""
from __future__ import annotations

import hashlib
import html
import os
import re
import time
import zlib
from pathlib import Path
from typing import Callable

import httpx

from . import __version__, mirror

BASE_URL = os.environ.get("PARLAIBERO_DATAVERSE_URL", "https://dataverse.harvard.edu").rstrip("/")
_HEADERS = {"User-Agent": f"parlaibero-mcp/{__version__}"}
_CACHE: dict[str, tuple[float, dict]] = {}
_TTL = 3600.0
_RETRY = 300.0                  # after a failure, how long Dataverse is left alone before trying it again
_down_until = 0.0
_MD5: dict[object, str] = {}    # file id → checksum, to find a file in the mirror
MIRRORED: set[str] = set()      # checksums of the files this process took from the mirror


class ChecksumError(IOError):
    """What arrived is not the published file."""


# What a Dataverse that is down looks like from here. When it is under maintenance it redirects to a web
# page, so the failure is an answer that is not JSON (ValueError) or not the file (ChecksumError).
_FAILURES = (httpx.HTTPError, ValueError, KeyError, TypeError, ChecksumError)


def _client(timeout: float = 60.0) -> httpx.Client:
    return httpx.Client(headers=_HEADERS, follow_redirects=True, timeout=httpx.Timeout(timeout, connect=10.0))


def _failed(e: Exception) -> None:
    """Remember that the whole site is failing, so that 16 countries do not wait for it 16 times. An
    error about one item (4xx) says nothing about the rest."""
    global _down_until
    if isinstance(e, httpx.HTTPStatusError) and e.response.status_code < 500:
        return
    _down_until = time.time() + _RETRY


def _with_mirror(from_dataverse: Callable, from_mirror: Callable):
    """Dataverse first; the mirror if it fails; both reasons if neither can."""
    reason = "it failed a moment ago"
    if time.time() >= _down_until:
        try:
            return from_dataverse()
        except _FAILURES as e:
            _failed(e)
            reason = f"{type(e).__name__}: {e}"
    try:
        return from_mirror()
    except (mirror.MirrorError, httpx.HTTPError, ChecksumError) as e:
        raise RuntimeError(f"Harvard Dataverse is not serving this ({reason}), and neither is the mirror "
                           f"({e}). Try again later; what is already downloaded keeps working.") from e


def dataset(doi: str) -> dict:
    """JSON of the latest published version of a dataset (cached for an hour; the mirror's, for minutes)."""
    hit = _CACHE.get(doi)
    if hit and time.time() - hit[0] < (_RETRY if hit[1].get("_mirror") else _TTL):
        return hit[1]

    def ask() -> dict:
        with _client() as c:
            r = c.get(f"{BASE_URL}/api/datasets/:persistentId/", params={"persistentId": f"doi:{doi}"})
            r.raise_for_status()
            data = r.json()["data"]
            data["latestVersion"]["metadataBlocks"]     # not a dataset if this is missing
            return data

    data = _with_mirror(ask, lambda: mirror.dataset(doi))
    _CACHE[doi] = (time.time(), data)
    return data


def summary(doi: str) -> dict:
    """Title, version, release date, license and file list of a dataset."""
    d = dataset(doi)
    v = d["latestVersion"]
    title = next((f["value"] for f in v["metadataBlocks"]["citation"]["fields"]
                  if f["typeName"] == "title"), "")
    files = []
    for f in v.get("files", []):
        df = f["dataFile"]
        md5 = (df.get("checksum") or {}).get("value") or df.get("md5")
        if md5:
            _MD5[df["id"]] = md5
        files.append({"id": df["id"], "filename": df["filename"], "size": df.get("filesize"), "md5": md5})
    return {
        "doi": doi,
        "url": f"https://doi.org/{doi}",
        "title": title,
        "version": f"{v.get('versionNumber')}.{v.get('versionMinorNumber')}",
        "release_time": v.get("releaseTime"),
        "license": (v.get("license") or {}).get("name"),
        "source": "mirror" if d.get("_mirror") else "dataverse",
        "files": files,
    }


def keep_newer(current: str | None, info: dict) -> None:
    """The mirror may hold an older edition than the one already here: never go back to it."""
    def number(v):
        return tuple(int(x) for x in re.findall(r"\d+", v or ""))
    if info["source"] == "mirror" and current and number(current) > number(info["version"]):
        raise RuntimeError(f"Harvard Dataverse is not answering and the mirror holds version {info['version']}, older "
                           f"than the {current} already downloaded. The local copy has not been touched.")


def citation(doi: str) -> str:
    def ask() -> str:
        with _client() as c:
            r = c.get(f"{BASE_URL}/api/datasets/:persistentId/versions/:latest-published/citation",
                      params={"persistentId": f"doi:{doi}"})
            r.raise_for_status()
            return html.unescape(re.sub(r"<[^>]+>", "", r.json()["data"]["message"]))

    return _with_mirror(ask, lambda: _record(doi, mirror.dataset(doi))["cita"])


def fetch_text(file_id: int | str) -> str:
    """A small text file, checked against its MD5 when it is known."""
    md5 = _MD5.get(file_id)

    def ask() -> str:
        with _client() as c:
            r = c.get(f"{BASE_URL}/api/access/datafile/{file_id}")
            r.raise_for_status()
        return checked(r.content)

    def copy() -> str:
        f = mirror.file(_checksum(file_id, md5))
        with _client() as c:
            r = c.get(f["url"])
            r.raise_for_status()
        return checked(zlib.decompress(r.content, 31) if f["gzip"] else r.content)

    def checked(content: bytes) -> str:
        if md5 and hashlib.md5(content).hexdigest() != md5:
            raise ChecksumError("what arrived is not the published file")
        return content.decode("utf-8")

    return copy() if _in_mirror(file_id) else _with_mirror(ask, copy)


def _in_mirror(file_id: int | str) -> bool:
    return str(file_id).startswith("md5:")


def _checksum(file_id: int | str, md5: str | None) -> str:
    md5 = md5 or _MD5.get(file_id) or (str(file_id)[4:] if _in_mirror(file_id) else None)
    if not md5:
        raise mirror.MirrorError("the checksum of the file is not known")
    return md5


def download(file_id: int | str, dest: Path, md5: str | None = None,
             progress: Callable[[int, int | None], None] | None = None) -> Path:
    """Stream a data file to `dest`, verifying its MD5 before keeping it. Dataverse first, then the mirror."""
    def copy() -> Path:
        want = _checksum(file_id, md5)
        f = mirror.file(want)
        out = _stream(f["url"], dest, want, progress, gzip=f["gzip"], total=f["size"])
        MIRRORED.add(want)
        return out

    if _in_mirror(file_id):
        return copy()
    return _with_mirror(lambda: _stream(f"{BASE_URL}/api/access/datafile/{file_id}", dest, md5, progress), copy)


def _stream(url: str, dest: Path, md5: str | None, progress: Callable[[int, int | None], None] | None,
            gzip: bool = False, total: int | None = None) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    h = hashlib.md5()
    done = 0
    unzip = zlib.decompressobj(31) if gzip else None
    try:
        with _client(timeout=600.0) as c, c.stream("GET", url) as r:
            r.raise_for_status()
            if total is None and "Content-Length" in r.headers:
                total = int(r.headers["Content-Length"])
            last = 0.0
            with part.open("wb") as out:
                for chunk in (r.iter_raw(chunk_size=1 << 20) if unzip else r.iter_bytes(chunk_size=1 << 20)):
                    if unzip:
                        try:
                            chunk = unzip.decompress(chunk)
                        except zlib.error as e:
                            raise ChecksumError(f"damaged file at {url}") from e
                    out.write(chunk)
                    h.update(chunk)
                    done += len(chunk)
                    if progress and time.time() - last > 1.0:
                        progress(done, total)
                        last = time.time()
        if md5 and h.hexdigest() != md5:
            raise ChecksumError(f"MD5 mismatch downloading {url}: got {h.hexdigest()}, expected {md5}")
    except BaseException:
        part.unlink(missing_ok=True)
        raise
    if progress:
        progress(done, done)
    part.replace(dest)
    return dest


def source_record(doi: str) -> dict:
    """The dataset's bibliographic record in the form the explorer (Diarios Explorer) uses for its
    country sources: same fields and the same citation string as its tools/fuentes_parlaibero.py,
    so a library written here is recognised there as coming from the same source."""
    return _record(doi, dataset(doi))


def _record(doi: str, d: dict) -> dict:
    v = d.get("latestVersion") or {}
    fields = (v.get("metadataBlocks") or {}).get("citation", {}).get("fields", [])

    def field(name):
        return next((f.get("value") for f in fields if f.get("typeName") == name), None)

    title = field("title") or ""
    authors = [{"nombre": a.get("authorName", {}).get("value", ""),
                "afiliacion": a.get("authorAffiliation", {}).get("value")} for a in (field("author") or [])]
    version = f"V{v['versionNumber']}" if v.get("versionNumber") is not None else None
    lic = v.get("license") if isinstance(v.get("license"), dict) else {"name": v.get("license")}
    url = f"https://doi.org/{doi}"
    year = str(d.get("publicationDate") or "")[:4]
    names = "; ".join(a["nombre"] for a in authors)
    return {
        "titulo": title, "autores": authors, "anio": int(year) if year.isdigit() else None,
        "editor": "Harvard Dataverse", "doi": doi, "url": url, "version_cita": version,
        "edition": f"{v.get('versionNumber')}.{v.get('versionMinorNumber')}",
        "licencia": (lic or {}).get("name"), "licencia_url": (lic or {}).get("uri"),
        "cita": f'{names}, {year}, "{title}", {url}, Harvard Dataverse{", " + version if version else ""}',
    }
