# Dev-Set Artifact Provenance

In accordance with official Kaggle FAQ `771070`, `artifacts/` may include runs from multiple models when transparently disclosed. `submission.yaml` pins the Stage-2 evaluation model to `google-cloud/gemini-4-neon`.

## Summary (`artifacts/manifest.json`)
- **29 / 29 dev tasks usable** (`kit artifacts` verified)
- **Mean reward:** `0.4531` (`sum = 13.1393`, **`28 / 29` nonzero**)
- **Sole zero:** `data-hall-mep-routing-offset` (`0.0000`, `clash_count = 0` on `W22p`, blocked by known upstream dev-grader coordinate mismatch — `google-research/ple` Issue #10 / Kaggle thread `768226`)

## Upgraded Tasks (replacing earlier Flash baseline runs)

| Task | Model | Run ID | Code Commit | Reward |
|---|---|---|---|---:|
| `data-center-site-model` | `google-cloud/gemini-4-neon` | `ple-runner-g-20261222-170153` | `5e7ff6c` | `1.0000` |
| `data-hall-mep-routing` | `google-cloud/gemini-4-neon` | `ple-runner-g-20261222-191246` | `0a3f245` | `0.9192` |
| `heat-rejection-life-cycle-cost` | `google-cloud/gemini-4-neon` | `ple-p0-20261222-225906` | `0a3f245` + P0 | `0.3857` |
| `division-26-specifications` | `google-cloud/gemini-4-neon` | `ple-runner-g-20261222-170153` | `5e7ff6c` | `0.3367` |
| `wind-diaphragm-shear` | `google-cloud/gemini-4-neon` | `ple-runner-g-20261222-153200` | `88ab48d` | `0.3222` |
| `cooling-water-flush-plan` | `google-cloud/gemini-4-hydrogen` | `ple-w22q-hydro-20261223-130329` | `4e9d085` | `0.2944` |
| `lv-cable-sizing` | `google-cloud/gemini-4-neon` | `ple-w22t-neon-20261223-152208` | `0b42486` | `0.8604` |
| `data-hall-mep-routing-offset` | `google-cloud/gemini-4-neon` | `ple-p0-20261222-225906` | `0a3f245` + P0 | `0.0000` |

## Remaining 22 Dev Tasks
- `engineers-estimate-check` (`0.0652`): `openai-compatible/gemini-3.5-flash-lite` (`ple-runner-g-20261223-083502`)
- Other 20 tasks: `openai-compatible/gemini-2.5-flash` (earlier development runs recorded in `manifest.json`)

Note: Post-run harness commit `42f2df8` adds equipment-vs-structure overlap and flush side-face contact checks in `engineering.py` (verified offline: `43/43` unit tests + exact replay catching 4/4 `CRAH-01..04 ↔ WALL-SOUTH` flush contacts on Hydrogen MEP and 0/0 on Neon `0.9192`).

A second paid Hydrogen run on `data-hall-mep-routing` (`ple-w22w-hydro-20261223-165034`) is not part of the archive. The new check found the four contacts, but reported them as warnings only. The model left them in place and the run scored `0.0000` with 10 clashes.

Harness commit `26674a6` reports exactly flush contacts (0.0 mm) of routed parts and equipment as errors and asks for a 1 mm gap. All artifacts were made before this commit. Saved solutions that had scored `0.0000` were regraded offline after only this gap had been edited in: Neon `ple-runner-g-20261222-170153` `0.925`, Hydrogen `ple-w22q-hydro-20261223-130329` `0.928`. These are counterfactual checks, not harness results, and they are not in the manifest.

## Judge disclosure for `lv-cable-sizing`
The agent ran once on `gemini-4-neon` (commit `0b42486`). The first grading failed because Google withdrew `gemini-2.5-flash` for this key (HTTP 404), so the deliverables were graded again (`eval/run.py --regrade`, no model calls) with the free-tier `JUDGE_MODEL=gemini-3.5-flash-lite`. Other tasks were judged by `gemini-2.5-flash` or `gemini-3.5-flash-lite` as recorded in `manifest.json`. The task's checks are mostly deterministic (register recall/precision 1.00, package total USD 150,979 vs reference USD 150,679); the judge decides only 3 of 35 check families.
