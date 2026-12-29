"""The mirror takes over when Dataverse fails, and only then. A local server plays both parts: no network."""
import gzip
import hashlib
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from parlaibero_mcp import dataverse, mirror, store
from parlaibero_mcp.catalog import COUNTRIES

DOI = COUNTRIES["SV"][2]
HEADER = ("id_session,id_int,legislature,legislative_session,session_number,date,session_type,intervention_order,"
          "speaker_raw,id_dep,speaker_name,sex,party,district,dm_speech,text\n")
CSV = (HEADER + "SV0010001,SV001000100001,2021,,1,2021-05-01,ordinaria,1,DIPUTADA UNO,1,Ana Uno,F,P,D,1,El agua\n").encode()
README = "Léame".encode()
FILES = {"SV_interventions.csv": CSV, "README.md": README}


def md5(b):
    return hashlib.md5(b).hexdigest()


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body=b"", kind="application/octet-stream", **headers):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        for k, v in headers.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        srv, path = self.server, self.path.split("?")[0]
        srv.seen.append(path)
        if path == "/status":
            return self.send(200, b"<html>maintenance</html>", "text/html")
        if path == "/index.json":
            return self.send(200, json.dumps(srv.index).encode()) if srv.index else self.send(404)
        if path.startswith("/mirror/"):
            return self.send(200, srv.mirror[path[8:]])
        if srv.mode == "maintenance":
            return self.send(301, Location=f"{srv.url}/status")
        if srv.mode == "503":
            return self.send(503)
        if path.endswith("/citation"):
            return self.send(200, json.dumps({"data": {"message": "Cita <a>de Dataverse</a>"}}).encode())
        if path.startswith("/api/datasets/"):
            return self.send(200, json.dumps({"data": {"publicationDate": "2026-09-07", "latestVersion": {
                "versionNumber": 2, "versionMinorNumber": 0, "license": {"name": "CC BY 4.0"},
                "metadataBlocks": {"citation": {"fields": [{"typeName": "title", "value": "T"}]}},
                "files": [{"dataFile": {"id": i, "filename": n, "filesize": len(b), "checksum": {"value": md5(b)}}}
                          for i, (n, b) in enumerate(FILES.items(), 1)]}}}).encode())
        if srv.mode == "files down":
            return self.send(301, Location=f"{srv.url}/status")
        self.send(200, list(FILES.values())[int(path.rsplit("/", 1)[1]) - 1])


@pytest.fixture()
def server(monkeypatch, tmp_path):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    srv.url = f"http://127.0.0.1:{srv.server_port}"
    srv.mode, srv.seen = "healthy", []
    srv.mirror = {"csv.gz": gzip.compress(CSV), "README.md": README}
    srv.index = {"schema": 1, "datasets": {DOI: {
        "title": "T", "year": "2026", "version": "2.0", "license": "CC BY 4.0", "license_url": "u",
        "authors": [{"name": "Uno, Ana"}],
        "files": [{"name": "SV_interventions.csv", "size": len(CSV), "md5": md5(CSV), "gzip": True,
                   "url": f"{srv.url}/mirror/csv.gz"},
                  {"name": "README.md", "size": len(README), "md5": md5(README), "gzip": False,
                   "url": f"{srv.url}/mirror/README.md"}]}}}
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setattr(dataverse, "BASE_URL", srv.url)
    monkeypatch.setattr(mirror, "INDEX_URL", f"{srv.url}/index.json")
    monkeypatch.setattr(mirror, "_index", None)
    monkeypatch.setattr(dataverse, "_down_until", 0.0)
    for name in ("_CACHE", "_MD5"):
        monkeypatch.setattr(dataverse, name, {})
    monkeypatch.setattr(dataverse, "MIRRORED", set())
    for name, path in (("HOME", tmp_path), ("DATA", tmp_path / "data"), ("DB", tmp_path / "t.duckdb"),
                       ("LIB_DB", tmp_path / "lib.duckdb")):
        if hasattr(store, name):
            monkeypatch.setattr(store, name, path)
    yield srv
    srv.shutdown()


def mirrored(srv):
    return [p for p in srv.seen if p.startswith("/mirror/") or p == "/index.json"]


def test_healthy_dataverse_never_touches_the_mirror(server):
    r = store.download_country("SV")
    assert r["rows"] == 1 and r["files_from_mirror"] == [] and not mirrored(server)
    assert dataverse.citation(DOI) == "Cita de Dataverse"


@pytest.mark.parametrize("mode", ["maintenance", "503"])
def test_everything_works_from_the_mirror(server, mode):
    server.mode = mode
    assert dataverse.summary(DOI)["source"] == "mirror"
    assert store.read_document("SV", "readme") == "Léame"
    r = store.download_country("SV")
    assert r["rows"] == 1 and r["version"] == "2.0"
    assert sorted(r["files_from_mirror"]) == ["README.md", "SV_interventions.csv"]
    assert (store.country_dir("SV") / "SV_interventions.csv").read_bytes() == CSV
    assert dataverse.citation(DOI) == f'Uno, Ana, 2026, "T", https://doi.org/{DOI}, Harvard Dataverse, V2'


def test_metadata_answers_but_the_files_do_not(server):
    server.mode = "files down"      # a web page with status 200 where the file should be
    r = store.download_country("SV")
    assert r["rows"] == 1 and len(r["files_from_mirror"]) == 2


def test_an_unreachable_dataverse_is_asked_once(server, monkeypatch):
    monkeypatch.setattr(dataverse, "BASE_URL", "http://127.0.0.1:9")
    dataverse.summary(DOI)
    assert dataverse._down_until > time.time()
    monkeypatch.setattr(dataverse, "BASE_URL", server.url)
    dataverse._CACHE.clear()
    server.seen.clear()
    dataverse.summary(DOI)
    assert not [p for p in server.seen if p.startswith("/api/")]
    monkeypatch.setattr(dataverse, "_down_until", 0.0)      # the wait is over: back to Dataverse
    dataverse._CACHE.clear()
    assert dataverse.summary(DOI)["source"] == "dataverse"


def test_a_damaged_mirror_is_rejected(server):
    server.mode = "maintenance"
    server.mirror["csv.gz"] = gzip.compress(CSV + b"x")
    with pytest.raises(Exception, match="MD5 mismatch"):
        store.download_country("SV")
    folder = store.country_dir("SV")
    assert not (folder / "SV_interventions.csv").exists() and not list(folder.glob("*.part"))


def test_another_edition_in_the_mirror_is_not_used(server):
    server.mode = "files down"
    for f in server.index["datasets"][DOI]["files"]:
        f["md5"] = "0" * 32
    with pytest.raises(RuntimeError, match="another edition"):
        store.download_country("SV")


def test_an_older_mirror_does_not_replace_a_newer_copy(server):
    server.mode = "maintenance"
    folder = store.country_dir("SV")
    folder.mkdir(parents=True)
    (folder / ".version").write_text("3.0")
    (folder / "SV_interventions.csv").write_text("newer")
    with pytest.raises(RuntimeError, match="older"):
        store.download_country("SV", force=True)
    assert (folder / "SV_interventions.csv").read_text() == "newer"


def test_both_down_says_so(server):
    server.mode, server.index = "maintenance", None
    with pytest.raises(RuntimeError, match="neither is the mirror"):
        dataverse.summary(DOI)


def test_when_dataverse_is_back_nothing_is_downloaded_again(server, monkeypatch):
    server.mode = "maintenance"
    store.download_country("SV")
    server.mode = "healthy"
    monkeypatch.setattr(dataverse, "_down_until", 0.0)
    dataverse._CACHE.clear()
    server.seen.clear()
    assert store.download_country("SV")["downloaded_files"] == [] and not mirrored(server)
