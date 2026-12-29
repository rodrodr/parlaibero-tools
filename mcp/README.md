# parlaibero-mcp

An [MCP](https://modelcontextprotocol.io) server that gives AI agents access to **ParlaIbero**:
10 million plenary interventions from the lower or single chambers of 16 Ibero-American countries,
linked to their deputies, deposited in [Harvard Dataverse](https://dataverse.harvard.edu/dataverse/parlaibero)
(CC BY 4.0, one DOI per country).

The server downloads each country's dataset once (MD5-verified, straight from Dataverse, or from an
[exact copy](https://github.com/rodrodr/parlaibero-datos) when Dataverse does not answer), loads it
into a local [DuckDB](https://duckdb.org) database and exposes tools to search, count and read it.
Nothing is sent anywhere: the only requests are plain GETs to Dataverse, to that
copy on GitHub if Dataverse fails and, for the word network, to the
Diarios Explorer's site for its expression tables.

**New here?** The [tutorial](https://tools.parlaibero.es/#en) follows four complete studies, from the
first request to the checks that change the conclusion, with real results, and has a card for each of the 34 tools
([en español](https://tools.parlaibero.es/#es)).

## Install

**Claude Desktop, no terminal needed**

1. [**Download the extension**](https://github.com/rodrodr/parlaibero-tools/releases/latest/download/ParlaIbero.mcpb) (Mac and Windows).
2. Double-click it. If nothing happens, drag it into the Claude window.
3. Click “Install” and ask, for example: *“Download El Salvador and tell me in which year water was discussed most on the floor”*.

There is nothing else to install: Claude supplies Python. The first start takes a little longer, while it fetches the connector.

- **To update**, download the extension again and open it.
- **If you had already set it up by hand**, first remove its block from `claude_desktop_config.json`; otherwise it will appear twice.
- **On Team or Enterprise accounts**, the organisation may block extensions. Ask for it to be allowed, or configure the server by hand.

**Every other program** needs [uv](https://docs.astral.sh/uv/getting-started/installation/). The package is on
[PyPI](https://pypi.org/project/parlaibero-mcp/); no clone is required. For the development version,
replace `parlaibero-mcp` with `--from "git+https://github.com/rodrodr/parlaibero-tools#subdirectory=mcp" parlaibero-mcp`.

**Claude Code**

```bash
claude mcp add parlaibero -s user -- uvx parlaibero-mcp
```

**Codex CLI**

```bash
codex mcp add parlaibero -- uvx parlaibero-mcp
```

**ChatGPT desktop app** and **Codex** share one configuration (`~/.codex/config.toml`). The command above
writes it; or add by hand:

```toml
[mcp_servers.parlaibero]
command = "uvx"
args = ["parlaibero-mcp"]
```

ChatGPT on the web only accepts remote servers, so it cannot use this one.

**VS Code**

```bash
code --add-mcp '{"name":"parlaibero","command":"uvx","args":["parlaibero-mcp"]}'
```

**OpenCode** (`~/.config/opencode/opencode.json`):

```json
{
  "mcp": {
    "parlaibero": { "type": "local", "command": ["uvx", "parlaibero-mcp"], "enabled": true }
  }
}
```

**Antigravity** (`~/.gemini/config/mcp_config.json`, or *MCP Servers → Manage → View raw config*),
**Claude Desktop** without the extension (`claude_desktop_config.json`), **Cursor** (`~/.cursor/mcp.json`), **Gemini CLI**
(`~/.gemini/settings.json`), **Windsurf** and most other clients use the same block:

```json
{
  "mcpServers": {
    "parlaibero": {
      "command": "uvx",
      "args": ["parlaibero-mcp"]
    }
  }
}
```

Desktop apps do not always see your shell's `PATH`: if the server fails to start, replace `"uvx"` with
the full path printed by `which uvx` (e.g. `/Users/you/.local/bin/uvx`).

To install it as a regular command instead: `uv tool install parlaibero-mcp`,
then use `parlaibero-mcp` as the command.

## Tools

**Getting and understanding the data**

| tool | what it does |
|---|---|
| `list_countries` | the 16 datasets: DOI, published version, download size, what is already local |
| `download_country` | download a country from Dataverse and load it (skips files already current) |
| `import_from_folder` | load CSV files you downloaded by hand from Dataverse |
| `get_documentation` | README, data dictionary, known limitations, process report, corpus facts (`en`/`es`/`pt`) — no download needed |
| `describe_data` | schema of the local tables, loaded countries, example queries |
| `coverage` | **check the base before reading a trend**: sessions, speech words, linked and sex-known shares per year or legislature, missing years, low-base periods, each corpus's linkage figures |
| `how_to_cite` | formatted citation of a country's dataset with DOI and version |

**Counting words over time**

| tool | what it does |
|---|---|
| `ngram_viewer` | Google Books Ngram-style series: several words or phrases at once (`,` separates series, `+` joins variants, `*` ends a prefix), per million words, raw counts or % of interventions, optional smoothing, one line per country if wanted. Every point carries its base (words, sessions) and low-base years are flagged. Can write the chart as **`.svg`** (figure for a paper or slide) or **`.html`** (hover read-out, dark mode, data table) |
| `term_counter` | totals for one or more terms: occurrences, interventions, sessions, speakers, by sex and party with per-million rates, and the **first and last use in each country** |
| `term_frequency` | one term grouped by year, decade, country, legislature, party, sex, speaker, session type or session (`by='session'` shows where a term concentrates — a way to date an event in each chamber) |

**Who speaks and how**

| tool | what it does |
|---|---|
| `share_of_voice` | share of words (or turns) and of speakers by sex or party, against the group's share of members on the register in that period, and their ratio (> 1 = speaks more than its weight) |
| `distinctive_words` | the words that most distinguish two groups — women vs men, party vs party, period vs period — by weighted log-odds with an informative Dirichlet prior (Monroe, Colaresi & Quinn 2008) |
| `kwic` | keyword-in-context concordance lines from a reproducible random sample |
| `collocations` | words over-represented around a term (Dunning log-likelihood) |
| `search_text` | find interventions by word, phrase or regex, with filters, newest first |
| `get_intervention` · `get_session` | read one turn with its context, or a whole session |

**Anything else, and reproducibility**

| tool | what it does |
|---|---|
| `query_sql` | read-only DuckDB SQL; the connection cannot write, read other files or reach the network |
| `export_result` | save a query's full result as CSV or Parquet for R, Python or Stata |
| `query_log` | every analysis run (tool, parameters, dataset versions); can write a Markdown methods note |

**Libraries: subsets for focused and comparative work**

| tool | what it does |
|---|---|
| `library_create` | gather the interventions on a topic, in a period or of a group, in **one or several countries**: one definition per country (terms — `min_occurrences` keeps those that discuss the topic rather than mention it —, filters, time window), recorded with the edition of the data. `event_dates` aligns each country's window on its own event |
| `library_describe` | what is in a library, per country: interventions, sessions, dates, speakers, words, linkage, share of the chair and of very long turns, years too thin to read as trends, the definitions — and warnings for comparing countries. Without a name, lists the libraries |
| `library_edit` | add or remove interventions (by id or by a query), or attach a note and tags; removed ones stay out when the library is rebuilt |
| `library_combine` | union, intersection or difference of two libraries |
| `library_rebuild` | after downloading a new edition: run the definitions again, find hand-added items and notes again by their text, report what came in and what was lost |
| `library_export` · `library_import` | for the [Diarios Explorer](https://explora.parlaibero.es/): **one `.2replib` per country** (the explorer holds one country at a time) plus an index (`.parlaibero-biblioteca.json`) that rebuilds the comparative library; optionally the items with metadata as CSV or Parquet. Importing checks every item (row → intervention → date and speaker) and reports what does not match |
| `delete` | `library_delete` (asks for `confirm=true`) |

Every analysis tool takes **`library=`** to work inside one; `distinctive_words` also compares a library
with the rest of its chambers (`field='library'`). Libraries are kept in their own file
(`~/.parlaibero/bibliotecas.duckdb`) and attached to every connection as `lib`, so `query_sql` can join
`lib.library_items` with `interventions`.

⚠ The explorer does not check which country a `.2replib` belongs to: import each file **with its own
country's CSV loaded**. The country is in the file name, the library name and its description. The
compatibility of the files is tested against the explorer's real engine, not a copy of it
(`diaries_explorer/explorer_src/test/ida_y_vuelta_mcp.mjs`).

**Networks on a library**

| tool | what it does |
|---|---|
| `cooccurrence_network` | **words**: the library's characteristic words and multi-word expressions (its lexicon against the rest of the country's corpus) joined when they occur in the same intervention more than chance, clustered into **themes**. Per theme: its terms, coverage, each party's rate per 1,000 words and the interventions to read first. The Diarios Explorer's method, ported and tested against its code |
| `comention_network` | **actors**: the people and institutions you list (as regular expressions) that are mentioned **in the same intervention**: co-occurrence (volume), NPMI (affinity beyond chance), Jaccard, Leiden communities, centralities, examples, and each actor's **bias** between two groups you define. It warns about ambiguous patterns. Without `entities` it first proposes candidates and builds nothing. Words and concepts are refused: they belong to `cooccurrence_network` |
| `mention_network` | **who names whom** on the floor: speaker → deputy in office that day (from the register) or → an external actor you declare. Separates talking *about* someone from speaking *to* them, leaves out the record's notes in brackets, and lists ambiguous names apart instead of guessing. In/out strength, PageRank, reciprocity, communities, a group → group matrix, E-I, asymmetric pairs, and a sample to check by hand |

The three are never mixed in one network. Each writes an interactive HTML page (light and dark, keyboard, a table
for every figure), CSV, JSON and a summary, **only** to the absolute `output_dir` you give, with the citation of
each dataset. In the pages, zooming moves the points, not the marks: nodes, thin lines and fixed-size arrowheads
keep their size on screen, and two controls (`max_node_size`, `max_edge_width`) cap them. Three layouts
(`layout`): force-directed, separated groups (each theme or community as its own disc) and the explorer's rings,
with up to 30 colours for groups. A library with several
countries gives one network per country. Examples, in words: *«the themes of my library on the pension reform»*;
*«which of the Supreme Court, the Government and the Armed Forces are mentioned together in my library, comparing
the left and right blocs»*. Definitions, rules, limits and the measured precision of `mention_network` are in the
resource `parlaibero://methods/networks`.

**Reading the themes** (since 0.6.1)

| tool | what it does |
|---|---|
| `theme_dossier` | the evidence to **read** each theme of a saved word network, so that a theme is more than a list of words: it rebuilds what the network read and proves it, then gives core and bridge terms, who sustains the theme (speakers, sessions), its profile by year, the words each group says more inside it, its stability when Leiden is re-run, and a reading sample stratified by group and year with passages from the record. It writes a codebook template |
| `check_codebook` | checks the codebook written after reading (themes, and their frames with the stance of each use): every quote must appear verbatim in the record. It draws a blind sample to code by a person and by the agent apart, then gives their agreement (Cohen's κ) and each theme's and frame's share by group with Wilson intervals |
| `theme_report` | the report that **interprets** the themes for the researcher, as Markdown and HTML. The agent writes the prose in a spec file, with every figure as a placeholder and every quote as a reference to the codebook. The engine fills and checks both, draws three figures with their tables (each theme's weight, by year, by group), and adds the seat of each quote (id, date, group, stance; never the speaker), what is measured versus what is reading, the method and the citation |

The engine prepares, checks and renders; the reading and the interpretation are the agent's, under the protocol of
`parlaibero://methods/networks` § 4. No language model is called by the server.

The resource `parlaibero://about` summarises the collection.

### Two filters that change results

Most analysis tools take `exclude_chair` and `max_turn_words`, and warn when you should use them:

- **`max_turn_words`** — the published corpora keep documents read into the record (committee
  reports, bills, lists) as speech when the record marks no separator. They sit in very long turns
  and, measured on 3 October 2026, hold **54 % of the speech words in Argentina, 26 % in Uruguay and
  25 % in Mexico**, against under 1 % in Spain or Brazil. Any rate per million words or share of
  words is affected; `max_turn_words=10000` leaves those turns out, and `coverage` reports the share
  per country (`long_turn_words_pct`).
- **`exclude_chair`** — the presiding officer's procedural turns (giving the floor, calling votes)
  can dominate a group. Comparing women and men deputies in Spain 2016-2023, the most distinctive
  "women's words" are *votación, votos, pausa* with the chair in, and *mujeres, violencia,
  igualdad, género* without it.

Rows without a date (6,187 in Ecuador, 44 in Costa Rica) are left out of anything by year or
period, and the tools say so.

### How words are counted

A word is a run of letters, digits or combining marks. Counts are whole-word, case- and
accent-insensitive (`nacion` = `Nación`), so `corrupción` does not count `anticorrupción` — add
it as a variant (`corrupción+anticorrupción`) if you want both. Accent and case variants are never
needed (`cambio climatico` is already `cambio climático`), and a stretch of text matched by several
variants counts once: `corrupc*+corrupción` counts the same as `corrupc*` (up to 0.6.1 it counted such
stretches once per variant). `n_words`, the precomputed word
table and every tool use this same definition, so their figures add up. Single words are served
from a precomputed table (instant); phrases and filters by party or deputy scan the text (seconds).

## Data model

```
interventions   country · id_session · id_int · legislature · legislative_session · session_number ·
                date · session_type · intervention_order · speaker_raw · id_dep · speaker_name ·
                sex · party · district · dm_speech · text · n_words · row_n
                (row_n = record number in the published CSV, the explorer's speech_id)
unigrams        word counts of speech rows by country, year and sex (accent-folded)
vocab           display form of each folded word
deputies        country + the core columns of every deputy register
deputies_{iso}  the full register of one country, with its own extra columns
datasets        what is loaded: DOI, version, source, rows, sessions, date range
lib.libraries · lib.library_items · lib.library_parts   the user's libraries (bibliotecas.duckdb)
```

Things worth knowing before drawing conclusions (the server also tells the agent):

- `dm_speech = 1` marks speech. Rows with `0` are cover pages, summaries, vote tallies and
  reproduced documents; `intervention_order = 0` is the session's Prolegomena.
- `sex`, `party` and `district` come from the deputy register and are empty when the speaker is
  not a linked deputy (ministers, clerks, collective or anonymous voices).
- Coverage, linkage and caveats differ by country: read `known_limitations` and `corpus_info`.
- `id_session` / `id_int` are stable within a published version, not across versions. Cite the
  dataset with its version.

## Command line

```bash
parlaibero-mcp                    # serve MCP over stdio (what clients run)
parlaibero-mcp download SV ES     # download and load countries ('all' for the 16)
parlaibero-mcp import ~/Downloads/parlaibero
parlaibero-mcp status
parlaibero-mcp reindex             # after upgrading: reloads each country from the files on disk
parlaibero-mcp remove SV
```

Large countries (Brazil, Mexico, Portugal, Ecuador, Spain: 1-1.5 GB each) are best downloaded from
the terminal so a client time-out does not interrupt them. All 16 take about 12 GB of downloads
plus 15 GB of database. Keep the downloaded CSVs (`~/.parlaibero/data/{ISO}/*.csv`): `reindex` reloads
from them after an upgrade, and without them a country has to be downloaded again.

## Configuration

| variable | default | |
|---|---|---|
| `PARLAIBERO_HOME` | `~/.parlaibero` | where downloads and the database live |
| `PARLAIBERO_DATAVERSE_URL` | `https://dataverse.harvard.edu` | Dataverse installation |
| `PARLAIBERO_MIRROR_URL` | index of `rodrodr/parlaibero-datos` | the copy used when Dataverse fails; empty turns it off |
| `PARLAIBERO_LOG` | `1` | `0` turns off the query log (`~/.parlaibero/query_log.jsonl`) |

## License

MIT for the code. The data are CC BY 4.0 and are cited per country with their DOI.

Grant PID2022-141706NB-C22 funded by MICIU/AEI/10.13039/501100011033 and by ERDF/EU.
