# EUREKA

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/workspace-dark.png">
  <img src="docs/workspace-light.png" alt="EUREKA knowledge atlas showing papers and concepts connected to attention, with a panel of supporting literature">
</picture>

Use the sun or moon in the header to switch themes. Select **Eureka** to go home, **Return to workspace** to resume, or **Lock** to end the session.

**[50,000-paper citation archive](docs/archive.md)** · Optional private search across Stanford ogbn-arxiv titles and 104,085 in-sample citation links. Includes a single-host Compose profile and measured HTTP results.

**[Explore the public research atlas](https://kote028.github.io/EUREKA/)** · No sign-in or workspace key required. Search titles and concepts, follow citation links and inspect 35 unvalidated research proposals. This read-only snapshot runs in the browser. The private app adds semantic retrieval, agent workflows and experiment controls.

The neural workspace indexes 1,200 papers with 8,720 graph nodes and 11,191 relationships. Explore cited evidence, rank prospective connections, inspect contradictory findings, review proposals and compare actual experiments. The original 200-paper snapshot remains available for replication.

[Integration study](docs/integration-report.md) • [Roadmap](docs/plan.md) • [Phase log](docs/tracker.md) • [Technical paper](docs/paper.md) • [Temporal results](results/links.md) • [API](docs/api.md) • [Interview guide](docs/interview.md)

## Get the full workspace

```bash
git clone https://github.com/kote028/EUREKA.git
cd EUREKA
python3 -m eureka.init
```

Run initialization once per checkout. It creates a private `.env` and refuses to overwrite existing credentials. To see the local editor key in your own terminal, run `grep '^EDITOR_KEY=' .env | cut -d= -f2`. Paste only its value into **Workspace key**. A temporary preview uses different credentials. Never post either key in a public issue or commit.

For a local copy of the public atlas alone, run `python3 -m http.server 8080 --bind 127.0.0.1 --directory docs` and visit [localhost](http://127.0.0.1:8080). The snapshot is built by `ops/public_atlas.py` from the expanded profile. Review the exported metadata before publishing changes.

## Installed deployment

The [deployment guide](docs/deploy.md) covers the single-origin build, automatic startup at login and optional temporary HTTPS preview. The installed local app uses http://127.0.0.1:3000 and /api/docs. Its user service is eureka.service. The preview uses a separate database and separate keys in state/share/access.env. The preview editor cannot start training. Run systemctl --user stop eureka-preview to stop sharing.

## Manual launch of the neural workspace

Open [the dashboard](http://127.0.0.1:3000) and use the value of EDITOR_KEY in the repository's private .env. For read-only access use READER_KEY. After installation, restart from the repository root with the following command when ports 3000 and 8000 are free.

```bash
ENABLE_CORA=1 ./ops/workspace.sh
```

Omit ENABLE_CORA to disable training. For a fresh Linux x86-64 checkout, install uv, curl, Node 22 or later and npm. Allow several GiB for the CPU dependencies and about 1.2 GiB for neural weights. Run these commands from the root.

```bash
./ops/replicate.sh
./ops/workspace.sh
```

The first command installs pinned CPU packages, downloads and verifies the assets, populates state/expanded.db, builds features and compiles the dashboard. Model revisions are in ops/models.json. The first build takes longer than a restart. Cached features and checkpoints containing workspace text live under state/. Keep that directory private. The launch script preserves existing keys.

Try searching for traffic forecasting, open a paper and choose Inspect evidence. Under Research gaps, prepare an attention × node classification proposal. Review the retrieval calls and plan, add a human assessment if appropriate, and approve or decline the report. The fixed Cora protocol has a separate execution gate. It requires Linux Bubblewrap, user namespaces and prlimit. All other plans support measurement entry only. The Conflicts view checks excerpts and optional three-way entailment. Results require human review.

## Lightweight launch

Run from this directory with Python 3.12, uv and Node 22 or later. Run the following once after cloning.

```bash
uv venv --python 3.12
uv pip install -r requirements.txt
test -f .env || .venv/bin/python -m eureka.init
(cd web && npm ci && npm run build)
```

Start the API in one terminal.

```bash
set -a
source .env
set +a
.venv/bin/uvicorn eureka.api:app --host 127.0.0.1 --port 8000
```

Start the dashboard in a second terminal.

```bash
cd web
npm start -- --hostname 127.0.0.1
```

Open [the dashboard](http://127.0.0.1:3000) and paste the value of EDITOR_KEY from .env. READER_KEY is read only. Keys stay in browser memory. Lock by reloading. Keep .env private. The page saves the latest run ID locally for restore.

Try “traffic forecasting”, select a paper, switch between its concept and citation neighborhoods, then open Research gaps. Inspect the background papers, prepare a proposal and decide whether to approve its text export. Approval does not run any code. Experiment tables come from saved training results and user submissions.

## Reproduce

```bash
source .venv/bin/activate
uv pip install "torch==2.10.0+cpu" --index-url https://download.pytorch.org/whl/cpu
uv pip install -r requirements-ml.txt
./ops/check.sh
```

The training step rewrites pilot checkpoints. Use a clean checkout for replication. The CPU wheel is pinned because 2.16 failed with PyG 2.8.1. For browser and local HTTP checks start both services first, export the keys as above, then run the following.

```bash
(cd web && npx playwright install chromium && npm test)
python ops/load.py
```

The base test run skips the ML module if PyG is absent. [Protocol](results/PROTOCOL.md) and [error analysis](results/notes.md) define evaluation scope. See results/local.json, http.json, attribution.json and links.json for raw measurements. Generated reports and submitted results are local to the workspace. This repository contains no human novelty ratings.

## Ingestion and projections

The API seeds an empty store from [the frozen selection](data/README.md). New records become visible on restart. Run the CLI with CONTACT_AGENT set to your application's identity and contact. OPENALEX_KEY and S2_KEY are optional provider credentials. Check applicable terms and quotas before use.

```bash
python -m eureka.ingest "graph neural networks" --since 2024
python -m eureka.project
```

The default fetch is one page per provider. Use --pages 10 --sources arxiv for a bounded import. Repeating the same source, query, year and rights options resumes the committed cursor. Use --restart after cursor expiry. The year filter is operator supplied. A completed source starts from its first page at the next invocation. No unattended scheduler is configured. Metadata defaults exclude abstracts. Enable --rights-cleared-abstracts only with appropriate rights for all sources. Import permitted UTF-8 text with python -m eureka.fulltext PAPER_ID PATH --license-url LICENSE_URL. Up to 2 MB is accepted. The operator must verify rights. Keep private text, private graph exports and credentials out of Git.

Open ontology/core.ttl in Protégé. ontology/shapes.ttl defines constraints. The project command validates, exports reified Turtle and queries citations locally. The editor adds reviewed subclasses to state/extensions.ttl. Rerun projection after editing. Logical inference is a separate library operation for bounded subgraphs. It is excluded from observed retrieval edges.

## Deployment and optional integrations

For a fresh Compose environment generate .env first, then run docker compose up --build. Stop local ports first. The API uses PostgreSQL and Redis in Compose. Set NEO4J_URL=bolt://graph:7687 and QDRANT_URL=http://vectors:6333 in .env after the services are ready and recreate the API to enable projection and remote vector reads. With NEO4J_URL enabled, graph retrieval performs Cypher traversal against the projected snapshot. The dashboard still uses an in-memory graph. Enable the monitor profile with docker compose --profile monitor up. Configure Grafana on localhost port 3001 to use http://prometheus:9090. These containers were not exercised here. Do not expose this development configuration publicly.

The base profile uses local LSA and deterministic terminology patterns. The neural profile uses SciBERT, SPECTER2, a MiniLM cross-encoder and three-way NLI. To prepare a fresh neural container profile run ./ops/assets.sh, then docker compose -f compose.yaml -f compose.neural.yaml up --build. Expanded seeding applies to empty databases only. Use a separate Compose project name for an independent deployment. Docker was unavailable for validation. This version is intended for local use. It has shared roles and a single in-process research queue.

## Integration checks

- Run ./ops/neural.sh for SciERC evaluation, neural retrieval and NLI. The test split is fetched by ./ops/assets.sh. Model provenance and error analysis are in the integration study.
- Run .venv/bin/python -m ops.cora_check for the fixed isolated experiment and MLflow check. A temporary tracking directory is used. Set MLFLOW_TRACKING_URI for persistent tracking of approved workspace trials.
- Run ./ops/storage.sh with initdb, pg_ctl and redis-server installed for socket-only storage checks. Test data stays in the printed temporary directory.
- Run ./ops/assets.sh services and ./ops/services.sh to start temporary Neo4j and Qdrant servers, verify projection parity and stop both. The cached archives passed checksum checks. If a release mirror changes, verify the version and archive before use.
- Run .venv/bin/python -m ops.expanded_load with the reader key exported against a warmed neural API. Use a fresh service process for a first-pass measurement. The separate Locust driver is in ops/locustfile.py.
- USE_PILOT_SCORES=1 adds the historical GraphSAGE score on eligible vocabulary pairs. It is disabled by default because temporal performance was weak. The proposal ranking is heuristic and has no independent novelty ratings.

The [current phase log](docs/tracker.md) records remaining scientific and operational requirements. Do not expose the development stack publicly.
