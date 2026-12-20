# Harness Writeup — PLE (Stage-1 Rubric)
## 1. Architecture  (serve.py WS server, task protocol, egress-only proxy)
## 2. Task understanding  (instruction.md+task.toml, deliverable mining, workspace inventory first)
## 3. Tool strategy  (MCP docs/sheets/email/CAD routing vs native ops)
## 4. Context management  (long-horizon summarizing, deliverable checklist, re-grounding)
## 5. Verification & error recovery  (self-check vs acceptance list, retry budgets, validators)
## 6. Model lane  (dev: AI Studio flash; submit: google-cloud/<id> by dev-set Pareto)
## 7. Ablations  (task x config -> score table)
## 8. Results & limitations

## Ablation log (dev, gemini-2.5-flash, backfeed-energization-reply)
- v1 starter (pi-opus NOTE): 0.164 (10/61 w-punkte, 17 rubrics) — eine von
  sieben Record-Baustellen gefunden; Judge: gemini-2.5-flash (Leaderboard:
  claude-opus-5-5, daher dev-Aproximation).
- v2 NOTE = erzwungenes Protokoll: (1) Vollständige Record-Exploration vor
  dem ersten Write, (2) Findings-Buch (Quelle, exaktes Zitat, Code-Klausel,
  Required Action, Verantwortlicher) vor Deliverables, (3) Exhaustivitäts-
  Regel (mehrere unabhängige Befunde; jeder Befund in JEDEM Deliverable),
  (4) Selbstabgleich gegen Instruktion+Buch. Commit d1b0a84.
- v2.1 + MCP-Regel (Anwendungsdaten über MCP-Tools lesen/schreiben statt
  Dateien editieren). Commit 23ce1a0. (Messung ausstehend — AI-Studio-
  Free-Quota 429; geplanter Run via Scheduler 07:40Z.)
- Kostenpunkt dev: ~0.05 $/task; 25 Schritte; Latenz unkritisch vs. 6h.

## Robustheit (Regel: Task-Crash = 0)
- pi stoppt ohne Final Message, wenn Modell-Quota stirbt -> Deliverables
  können halbfertig bleiben. Geplante Härtung: partielle FINAL_MESSAGE +
  Checkpointing kritischer Artefakte nach jedem Finding.
