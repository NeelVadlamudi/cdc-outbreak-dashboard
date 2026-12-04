# Release readiness

The product has one main job: answer a public respiratory-surveillance question and make it possible to verify the result. It is for research and education, not clinical decisions or official CDC guidance.

## Evidence and limits

The Ask example reads the same published dashboard snapshot as the site. It reports a value, a source table, the source reporting week, and the snapshot build date. Opening the example does not call the live API. The browser regression test verifies it still works after a live request fails.

The model comparison below is from archived runs of Gemini 3.5 Flash Lite on the frozen `cdc-q60-v1` suite, not a statement about today's live API or a controlled repeat on one commit.

| Eval date | Numeric accuracy | Correct refusals | False refusals | Grounding |
| --- | ---: | ---: | ---: | ---: |
| [Oct 20 baseline](../evals/baseline.json) | 91.7% | 75.0% | 6.2% | 100.0% |
| [Nov 28](../evals/results/gemini-3.5-flash-lite_2026-11-28.json) | 87.5% | 83.3% | 12.5% | 100.0% |
| [Dec 2](../evals/results/gemini-3.5-flash-lite_2026-12-02.json) | 97.9% | 91.7% | 2.1% | 100.0% |
| [Dec 3](../evals/results/gemini-3.5-flash-lite_2026-12-03.json) | 95.8% | 91.7% | 4.2% | 100.0% |
| [Dec 4](../evals/results/gemini-3.5-flash-lite_2026-12-04.json) | 89.6% | 91.7% | 10.4% | 100.0% |

Three answerable questions (`n13`, `n16`, and `n25`) switched from correct on Dec 3 to refused on Dec 4, even though grounding stayed at 100%. The earlier Nov 28 run is rejected for false refusals despite perfect grounding. The Dec 4 run passes the original baseline tolerance, but it is weaker than Dec 3; the gate is a regression guard, not a guarantee of quality.

Use the existing five-percentage-point alert policy as the release tolerance, rather than fitting it to the best recent run. Numeric accuracy and false refusals cover 48 answerable prompts; correct refusals cover 12, so one changed refusal is about 8.3 points. Keep those denominators in mind when interpreting a score.

The [Pages release fix](https://github.com/NeelVadlamudi/cdc-outbreak-dashboard/pull/26) gives each deployment attempt a unique artifact and waits until it is visible. A green build or deploy is not enough; check that the public site really serves the matching generation.

## Before tagging v1.0

1. Run CI and verify the public Ask example on a phone-sized screen. Confirm that it shows the reporting week and source and remains available if live Ask fails.
2. Run the frozen eval twice against the same candidate commit and model. Point the local API at `evals/snapshot.duckdb` with `CDC_DB_PATH` and `INGEST_ON_STARTUP=false`, then use `python evals/run_evals.py --model gemini-3.5-flash-lite --url http://127.0.0.1:8000` with the configured model credentials. Record the commit, model, snapshot, and both result paths. For each, run:
   ```bash
   python scripts/check_grounding_gate.py --require-artifact --eval-result path/to/evaluation.json
   ```
   The gate rejects missing, invalid, or non-comparable evidence and rejects a decline greater than five points in any scored metric (an increase for false refusals). The full nightly uses the same guard and records its result without blocking static-data publishing. Do not promote an Ask release on a failing result.
3. Verify two consecutive scheduled data refreshes on the [public status endpoint](https://neelvadlamudi.github.io/cdc-outbreak-dashboard/data/status.json). For each, record the nightly run ID, Pages run ID, and observed public build timestamp. Confirm the reporting week shown on the product matches the source data, not necessarily the build date.
4. Ask three people unfamiliar with the app to try this, without a walkthrough: **“Find a COVID-19 positivity figure. Show which source and reporting week it came from, and tell me whether you used a snapshot or asked live.”** Record completion, time, and where each person hesitated. Keep responses anonymous; do not collect medical or patient details. All three should find and verify the figure and distinguish the two paths unaided.
5. Tag `v1.0` only when steps 1–4 have evidence. No extra charts or models are required to clear these checks.
