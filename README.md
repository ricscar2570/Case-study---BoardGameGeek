# BoardGameGeek | Master data, entity resolution and knowledge graph

How do you update a catalog without attributing a game to the wrong designer?
This local reference implementation keeps ambiguous updates out of the published
graph, records the source and decision, and lets a curator submit a correction.
All examples and measurements use synthetic data. No credentials or live API required.

## Try a disputed credit

Use Python 3.12 on Linux in a fresh checkout. Skip LFS downloads with
`GIT_LFS_SKIP_SMUDGE=1` when cloning. Run from the repository root.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m catalog demo.db seed examples/agents.json
python -m catalog demo.db xml examples/games.xml 1
python -m catalog demo.db apply examples/update.json
python -m catalog demo.db apply examples/update.json
python -m catalog demo.db peers 2
```

The second update returns `replay`. Game 101 keeps its previous title and
credit because the proposed author is unknown. Game 102 resolves a spelling
variant. The path from designer 2 to designer 3 runs through game 101,
Paper Moon and game 102. Sharing a publisher does not imply coauthorship.

## What runs

- **Authority registry** with typed IDs and publisher context. Seed once per database.
- **Incremental publication** with ordered checkpoints, immutable batch hashes,
  audit history, corrections and tombstones. Each batch commits atomically.
- **Record linkage** using publisher blocks, normalized name tokens, similarity,
  minimum margin and abstention. Inspect `review` before making corrections.
- **Relational knowledge graph** with game nodes, authority nodes and typed
  edges. SQL computes two-hop counts and four-hop witness paths.
- [Contracts, investigation queries, failure recovery and boundaries](OPERATIONS.md)

## Reproduce the evidence

```bash
python check_legacy.py
bash verify.sh
```

[Verification log](evidence/verification.txt) · [Three additional graph runs](evidence/graph-repeat.jsonl)

| Exercise | Local observation |
| --- | --- |
| Python tests and CLI | 38 tests plus demo, 100% statement coverage of catalog/ |
| Synthetic designer linkage | 9,700 correct links, 300 missed, zero wrong links across 20,000 queries |
| Graph scale | 10M game nodes, 20M edges, 100,000 designer–publisher pairs, zero mismatches |
| Three large runs | Median of three per-run median two-hop query times 2.2074 s |

The linkage exercise uses ten random names per publisher and unrelated random
negatives. Precision 100% and recall 97% describe only this fixture. Similar
unregistered names can still cause false links. Homonyms and near ties have
separate unit tests. No accuracy estimate for live BGG data is implied.

Graph timing uses Python 3.12.16 and DuckDB 1.4.4 on shared Linux compute,
two threads and an 850 MB engine memory setting. Process RSS can exceed it.
Run each benchmark in a fresh process with free local spill space. The bulk
SQL generator bypasses XML, linkage and per-event persistence. Validation
checks IDs, titles, endpoints, cardinality and both target formulas. Three
queries per run materialize all group counts and compare with a Python oracle.
Times vary with CPU and disk contention. CI gates correctness, not latency.

## Original research archive

The following describes the original notebook workspace only. The new package
has no dependency on its data or network code.

# BoardGameGeek Data Case Study

> **Repository status:** exploratory data-analysis case study.

This repository is a Jupyter-based analysis workspace built around BoardGameGeek-derived board-game data. It is preserved as a portfolio case study and research workspace rather than a production application.

## What is in the repository

- `BoardGameTHIS!!!.ipynb` — main exploratory-analysis notebook.
- `UpdateDB.ipynb` — notebook used for dataset update/preparation work.
- `bgg_data_documentation.txt` — notes describing the data.
- CSV snapshots for games and reduced designer, artist, mechanic and publisher data.

## Scope

The repository demonstrates notebook-based data exploration, preparation and analysis in the board-game domain. The committed CSV files are snapshots used by the analysis; they should not be interpreted as a live or complete mirror of BoardGameGeek.

## Portfolio classification

**Category:** Data Analytics / Jupyter case study  
**Maturity:** exploratory analysis workspace  
**Use:** portfolio, research history and reproducibility of the notebooks

This repository is intentionally kept separate from deployable software projects and from production systems.
