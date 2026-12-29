"""The fallback copy of the datasets, for when Harvard Dataverse does not answer.

An index (JSON) says, for each DOI, which edition the mirror holds and, for each file, its name, size,
MD5 and address. The files are the published ones, byte for byte: a file is only ever looked up by the
MD5 that Dataverse gave it, and checked against it after downloading. The reference is still the DOI.
"""
from __future__ import annotations

import os
import time

import httpx

INDEX_URL = os.environ.get("PARLAIBERO_MIRROR_URL",
                           "https://raw.githubusercontent.com/rodrodr/parlaibero-datos/main/index.json").strip()
SCHEMA = 1
_TTL = 3600.0
_index: tuple[float, dict] | None = None


class MirrorError(RuntimeError):
    """The mirror cannot serve what was asked."""


def index() -> dict:
    global _index
    if _index and time.time() - _index[0] < _TTL:
        return _index[1]
    if not INDEX_URL:
        raise MirrorError("the mirror is switched off (PARLAIBERO_MIRROR_URL is empty)")
    try:
        r = httpx.get(INDEX_URL, follow_redirects=True, timeout=httpx.Timeout(30.0, connect=10.0))
        r.raise_for_status()
        data = r.json()
    except (httpx.HTTPError, ValueError) as e:
        raise MirrorError(f"the mirror index could not be read ({e})") from e
    if data.get("schema") != SCHEMA:
        raise MirrorError(f"the mirror index has schema {data.get('schema')}, this version reads {SCHEMA}: "
                          f"update the connector")
    _index = (time.time(), data)
    return data


def dataset(doi: str) -> dict:
    """The mirrored edition of a dataset, in the shape of Dataverse's own JSON, so that every reader of
    one reads the other. File ids are `md5:<checksum>`."""
    d = index()["datasets"].get(doi)
    if d is None:
        raise MirrorError(f"the mirror does not hold doi:{doi}")
    major, minor = d["version"].split(".")
    return {
        "publicationDate": d["year"], "_mirror": True,
        "latestVersion": {
            "versionNumber": int(major), "versionMinorNumber": int(minor), "releaseTime": None,
            "license": {"name": d["license"], "uri": d["license_url"]},
            "metadataBlocks": {"citation": {"fields": [
                {"typeName": "title", "value": d["title"]},
                {"typeName": "author", "value": [
                    {"authorName": {"value": a["name"]}, "authorAffiliation": {"value": a.get("affiliation")}}
                    for a in d["authors"]]}]}},
            "files": [{"dataFile": {"id": f"md5:{f['md5']}", "filename": f["name"], "filesize": f["size"],
                                    "checksum": {"type": "MD5", "value": f["md5"]}}} for f in d["files"]],
        },
    }


def file(md5: str) -> dict:
    """The mirrored file with this checksum: name, size, url, gzip."""
    for d in index()["datasets"].values():
        for f in d["files"]:
            if f["md5"] == md5:
                return f
    raise MirrorError("the mirror does not hold this file (it may keep another edition of the dataset)")
