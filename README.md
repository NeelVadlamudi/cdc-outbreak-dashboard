# CDC Outbreak Dashboard

Public respiratory surveillance with a visible path from each answer back to its data.

[Try Ask](https://neelvadlamudi.github.io/cdc-outbreak-dashboard/app/ask/) · [Live dashboard](https://neelvadlamudi.github.io/cdc-outbreak-dashboard/) · [Release checklist](docs/RELEASE_READINESS.md) · [Data sources](docs/DATA_SOURCES.md)

## 90-second walkthrough

1. **0:00–0:25 · Get a number.** Open Ask and choose **Try an instant example**. Find the positivity figure, source table, and CDC reporting week. The example is a published snapshot, not an AI answer or a call to the backend.
2. **0:25–0:55 · Check the live route.** Choose **Ask this question live**. Open the tool details in the response to check which table and reporting week it used. Free hosting can delay the first answer; the snapshot remains usable if the API is unavailable.
3. **0:55–1:30 · Check how it ships.** Compare the [public run status](https://neelvadlamudi.github.io/cdc-outbreak-dashboard/data/status.json) with the reporting week. Read the [release evidence](docs/RELEASE_READINESS.md) to see why a grounded answer is not necessarily a correct answer.

```mermaid
flowchart LR
    A["Public CDC datasets"] --> B["Ingestion and DuckDB"]
    B --> C["GitHub Pages: static dashboard and example"]
    B --> D["FastAPI: live Ask tools"]
    D --> E["Answer with source provenance"]
    F["Frozen eval snapshot and 60 questions"] --> G["Answer-quality release gate"]
```

## What is published

The dashboard brings together public COVID-19, influenza and RSV surveillance tables. A tool-calling assistant can answer questions from those tables and show its source weeks and tool results. The project is for research, education and situational awareness—not clinical decisions or official CDC guidance.

The build time tells you when the pipeline published; the source reporting week tells you which observations the dashboard shows. Check the published [run status](https://neelvadlamudi.github.io/cdc-outbreak-dashboard/data/status.json), [dashboard payload](https://neelvadlamudi.github.io/cdc-outbreak-dashboard/data/dashboard.json) and API health response separately.

The main outlook is **last-week persistence**. The published [backtests](https://neelvadlamudi.github.io/cdc-outbreak-dashboard/data/backtest.json) report that the experimental LSTM and XGBoost models did not beat it on the evaluated series. The product keeps the baseline in front rather than presenting a more complicated model as an improvement by default.

## Data and serving path

CDC open data → ingestion and cleaning → DuckDB → FastAPI → React dashboard and checked tool answers.

The ingestion layer handles surveillance tables independently so one source failure need not discard the others. Supplementary sources carry their own provenance. The API serves query results; model training is not part of a forecast read request.

The charts and tables are static files on Pages, refreshed each night, so they load without the API. Only live Ask and the surge simulator call a separate API service, which can take up to a minute to wake on free hosting.

## Answer checking is measured, not assumed

`POST /api/agent/ask` uses defined tools and a number checker. The checker compares numerical claims with returned values. Refusals and unverified responses are part of the contract; passing that check is not proof that every interpretation is correct.

The frozen **60-question** evaluation uses `evals/snapshot.duckdb`. It is separate from the live surveillance database so results can be compared on the same inputs. A historical evaluation score should always name its run, model and data snapshot. This README does not present an old score as current performance.

The [answer-quality gate](scripts/check_grounding_gate.py) checks numeric accuracy, tool choice, correct refusals, false refusals and grounding against a comparable baseline. Ordinary CI can skip if no result is supplied; a release check uses `--require-artifact` and cannot skip. See the [evaluation card](evals/HF_CARD.md) and [system boundaries](docs/BOUNDARIES.md).

## Live data and evaluation data stay separate

| Artifact | Purpose |
| --- | --- |
| `cdc-data-latest` release, `cdc_surveillance.duckdb` asset | Refreshed database for the API. |
| `evals/snapshot.duckdb` | Fixed evaluation input; do not replace it with the latest pull. |
| `site/data/` | Static dashboard metrics, run status, backtests and evaluation summaries. |

The startup fetch can fall back to the frozen snapshot if it cannot download the release. Inspect `/api/health` for `data_plane`, `as_of` and per-table freshness; do not call a fallback snapshot a current feed.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Configure local settings before starting the API.
uvicorn backend.main:app --reload
```

In another terminal:

```bash
cd frontend
npm ci
npm run dev
```

The assistant supports a local Ollama setup or an optional hosted model. Configure the environment as described in `.env.example`; do not put credentials in source files or documentation.

## Test and operate

```bash
make lint
make test
# Requires the configured model and frozen evaluation database.
make eval
```

The [refresh workflow](.github/workflows/nightly.yml) is scheduled twice daily. It refreshes DuckDB, publishes the data release and dashboard artifacts, and runs evaluations and backtests on its full-run path. Workflow configuration is not a guarantee of an on-time start; the published run link is the record of what happened.

The API also has request limits. Temporary storage on the free service means some counters reset on restart. The capacity simulator is illustrative, and anomaly flags are statistical checks rather than diagnoses.

## Limits and license

Surveillance records describe reporting weeks and may be revised. Coverage and publication dates differ by source; no national summary is a substitute for local clinical information. A model that fails to beat persistence remains experimental.

Independent project, not affiliated with the CDC. Code is [MIT licensed](LICENSE); source-data terms are documented separately in [DATA_SOURCES.md](docs/DATA_SOURCES.md).
