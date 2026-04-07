# Claude Code — LDS Outdoor Activity Form Filler

## What this project is

A Python CLI that acts as a minimal-question interview agent for LDS outdoor activity
planning. The user answers one set of questions; the script pre-fills both official
Church PDF forms and saves the session as JSON for future reprints or corrections.

## Project structure

| File / folder | Purpose |
|---------------|---------|
| `activity_planner.py` | Main script — interview, PDF filling, session save/load |
| `requirements.txt` | Python dependencies (`pypdf`, `reportlab`) |
| `my_defaults.json` | **Gitignored** — personal defaults (ward, leader info, quorum drivers) |
| `defaults_template.json` | Tracked template — copy to `my_defaults.json` and fill in |
| `.gitignore` | Excludes `my_defaults.json`, `output/`, Python cache |
| `event_and_activity_plan.pdf` | Source form — **read-only, never overwrite** |
| `2017_parental_or_guardian_permission_medical_release.pdf` | Source form — **read-only, never overwrite** |
| `output/` | All generated files — gitignored |
| `docs/activity_planner.md` | Component reference — interview flow, defaults, PDF fields, field mappings |
| `docs/CHANGELOG_activity_planner.md` | Change history for `activity_planner.py` |

## Read these docs before touching related code

| File | What it documents |
|------|-------------------|
| `docs/activity_planner.md` | Interview order, defaults system, quorum selection, PDF filling strategy, form fields and character limits, field name mappings |

If it contradicts the code, flag it — don't silently follow either one.

## How to run

```bash
# One-time setup
pip install -r requirements.txt

# Inspect PDF field names (run once to verify fillable fields exist)
python activity_planner.py --inspect

# Run the interactive interview and fill forms
python activity_planner.py

# Reload a previous session (skips re-entering data)
python activity_planner.py --load output/session_YYYYMMDD_HHMMSS.json

# Generate text summary only (no PDF writing)
python activity_planner.py --text-only
```

## Coding conventions

- Python 3.9+ (`from __future__ import annotations` enables `dict | None` union syntax)
- Dependencies: `pypdf >= 4.0`, `reportlab >= 4.0`
- All output goes to `output/` — **never modify the source PDFs**
- When adding a new interview question: update `collect_event_info()`, `FIELD_LIMITS`,
  and the relevant mapping function (`map_event_plan_fields` or `map_medical_form_fields`)
  in the same change

## Workflow rules for Claude

- Read `docs/CHANGELOG_activity_planner.md` before modifying `activity_planner.py`
- Read `docs/activity_planner.md` before changing interview flow, defaults, or PDF logic
- Do not update docs or changelogs until the user confirms a change works
- PDF AcroForm field names have been confirmed via `--inspect` (2026-04-06) — do not
  guess field names; consult `docs/activity_planner.md` for the confirmed mapping

## Ignored (do not create or reference)

- `my_defaults.json`, `output/`, `__pycache__/`, `*.pyc`, `.DS_Store`
