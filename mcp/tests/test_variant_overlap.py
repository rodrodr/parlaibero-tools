"""A stretch of text matched by several '+' variants counts once (fixed in 0.6.2).

Up to 0.6.1 each variant was counted on its own and the counts were added. Matching ignores case and accents, so
'cambio climático+cambio climatico' counted every occurrence twice (ES 2003-2025: 4,885 → 9,770 with the same
2,466 interventions), and a prefix counted again the exact form it covers ('corrupc*+corrupción').
No network, no downloaded data: `uv run --with pytest pytest`."""
import csv
import json

import duckdb
import pytest

from parlaibero_mcp import analysis, library, store
from parlaibero_mcp.analysis import _NORM, Filters, _series_count_rx

HEADER = store.INTERVENTION_COLUMNS
_S = ["SV0010001", None, "1", "1", "1", "2020-03-01", "ordinaria", None, "DIPUTADA RUIZ", "d1", "Eva Ruiz", "F", "A",
      "X", "1", None]
TEXTS = [
    "El cambio climático es real. El CAMBIO CLIMATICO también.",      # 2 × cambio climático
    "Hablemos del cambio climatico y de la corrupción.",              # 1 × cambio climático, 1 × corrupción
    "La corrupción, las corrupciones y la anticorrupción.",           # 2 × corrupc* (anticorrupción is another word)
    "Nada que ver con el cambio de clima.",
]
ROWS = [[*_S[:1], f"SV00100010000{i}", *_S[2:7], str(i), *_S[8:15], t] for i, t in enumerate(TEXTS, 1)]
SOURCE = {"titulo": "test", "doi": "10.7910/DVN/MUJU6A", "edition": "2.0"}


def _n(variants, text):
    return duckdb.execute(f"SELECT len(regexp_extract_all({_NORM}, ?)) FROM (SELECT ? AS text)",
                          [_series_count_rx(variants), text]).fetchone()[0]


@pytest.mark.parametrize("variants,alone,text,n", [
    # accent twins are one variant
    (["cambio climático", "cambio climatico"], ["cambio climático"], TEXTS[0], 2),
    # a prefix covers the exact form, in either order
    (["corrupc*", "corrupción"], ["corrupc*"], TEXTS[2], 2),
    (["corrupción", "corrupc*"], ["corrupc*"], TEXTS[2], 2),
    # a phrase and a shorter variant that starts it: the phrase is one occurrence, the lone word another
    (["reforma", "reforma da previdência"], ["reforma"], "a reforma da previdência e a reforma", 2),
])
def test_overlapping_variants_count_once(variants, alone, text, n):
    assert _n(variants, text) == _n(alone, text) == n


def test_disjoint_variants_still_add_up():
    text = "feminicidio, femicidio y FEMINICIDIO"
    assert _n(["feminicidio", "femicidio"], text) == _n(["feminicidio"], text) + _n(["femicidio"], text) == 3


@pytest.fixture()
def home(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "HOME", tmp_path)
    monkeypatch.setattr(store, "DATA", tmp_path / "data")
    monkeypatch.setattr(store, "DB", tmp_path / "parlaibero.duckdb")
    monkeypatch.setattr(store, "LIBDB", tmp_path / "bibliotecas.duckdb")
    monkeypatch.setattr(store, "LOG_DISABLED", True)
    folder = tmp_path / "data" / "SV"
    folder.mkdir(parents=True)
    with open(folder / "SV_interventions.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(HEADER)
        w.writerows(ROWS)
    (folder / ".source.json").write_text(json.dumps(SOURCE), encoding="utf-8")
    store.import_country("SV", folder, source="test", version="2.0", title="SV")
    return tmp_path


def _tf(pattern):
    r = analysis.term_frequency(pattern, Filters(countries=["SV"]), by="country")["rows"][0]
    return r["occurrences"], r["interventions_using"]


@pytest.mark.parametrize("pattern,alone,expected", [
    ("cambio climático+cambio climatico", "cambio climático", (3, 2)),
    ("corrupc*+corrupción", "corrupc*", (3, 2)),
])
def test_term_frequency(home, pattern, alone, expected):
    assert _tf(pattern) == _tf(alone) == expected


def test_term_counter(home):
    t = analysis.term_counter("cambio climático+cambio climatico, corrupción+corrupc*", Filters(countries=["SV"]))
    assert [(x["occurrences"], x["interventions"]) for x in t["terms"]] == [(3, 2), (3, 2)]


@pytest.mark.parametrize("party,method", [(None, "unigram index"), ("A", "exact scan")])
def test_ngram_viewer_both_paths(home, party, method):
    # a party filter sends single words to the exact scan, the path that summed the variants
    r = analysis.ngram_viewer("corrupc*+corrupción, cambio climático+cambio climatico",
                              Filters(countries=["SV"], party=party), measure="count")
    one, two = r["series"]
    assert one["method"] == method and two["method"] == "exact scan"
    assert sum(p["count"] for p in one["points"]) == 3
    assert sum(p["count"] for p in two["points"]) == 3


def test_library_min_occurrences(home):
    # row 2 uses each term once: summing the variants gave it 2 and let it in
    library.create("clima", ["SV"], terms="cambio climático+cambio climatico", min_occurrences=2)
    library.create("corrupcion", ["SV"], terms="corrupción+corrupc*", min_occurrences=2)
    ids = {name: sorted(r[0] for r in store.run_query(
        "SELECT l.id_int FROM lib.library_items l JOIN lib.libraries b ON b.id = l.library_id WHERE b.name = ?",
        [name])[1]) for name in ("clima", "corrupcion")}
    assert ids == {"clima": ["SV001000100001"], "corrupcion": ["SV001000100003"]}
