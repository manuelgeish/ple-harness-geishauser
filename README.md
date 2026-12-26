# ple-runner-g: deterministic engineering checks around the Pi coding agent

Entry for the Kaggle competition *Physical-Engineering's Last Exam*. The harness wraps the
open-source [Pi](https://github.com/badlogic/pi-mono) coding agent
(`@earendil-works/pi-coding-agent`, pinned to `1.1.0`) and runs on `google-cloud/gemini-4-neon`.
Reading project files, checking 3D geometry and checking deliverables happen in local Python
code, not in the model.

## Flow of one task

1. `index_context.py` extracts text from PDF, DOCX and XLSX files into `.context/` and renders
   drawing sheets before the first model request.
2. `harness.py` derives a first `contract.json` (output paths, tables, limits) from the brief and
   places the helper scripts in a temporary folder of the task container.
3. Pi works on the task. `task-tools.ts` runs its `read`, `write`, `edit` and `bash` tools in the
   task container. MCP servers of the task are passed through.
4. `engineering.py` checks the files: tables and balances, ZIP members, DXF layers, and for IFC
   models clashes, flush contacts, connectivity and coverage. `py_check.py` runs delivered scripts.
5. A second pass with a fresh context gets the check results and corrects the deliverables.
6. If late edits broke a package, the last clean snapshot is restored.

## Files

| File | Purpose |
|---|---|
| `submission.yaml` | Model, install and serve commands |
| `serve.py`, `taskbridge.py` | WebSocket server, serve protocol and local HTTP relay |
| `harness.py` | Prompts, Pi configuration and control flow |
| `engineering.py`, `py_check.py` | Deterministic checks inside the task container |
| `routing.py` | Orthogonal routing helpers for pipes, trays and busways |
| `index_context.py`, `coerce_formats.py` | Document index, last-resort DOCX/ZIP creation |
| `docs/engineering.md` | Reference for the checks and the contract format |
| `docs/artifacts-provenance.md` | Model, run and commit behind each dev-set artifact |
| `artifacts/` | Dev-set deliverables, trajectories and manifest |

## Tests

    pip install -r requirements.txt
    PYTHONPATH=.:tests python -m unittest tests/test_engineering.py tests/test_routing.py tests/test_w22o.py

Tests that need `ifcopenshell` or `openpyxl` are skipped if the package is missing.

## Origin and license

`serve.py`, `taskbridge.py`, `task-tools.ts` and the first version of `harness.py` come from the
`pi-opus` sample of the official [`ple-kit`](https://github.com/google-research/ple). Apache
License 2.0, see `LICENSE`.
