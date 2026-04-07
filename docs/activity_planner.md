# Activity Planner — Component Reference

> **Status:** Active development  
> **Source file:** [`activity_planner.py`](../activity_planner.py)  
> **Last reviewed:** 2026-04-06

## Purpose

`activity_planner.py` is the single script that drives the entire workflow. It
collects event details through a conversational CLI, optionally pre-loaded from
`my_defaults.json`, then either fills the two official LDS PDF forms via AcroForm
field writing or generates a structured plain-text summary as a fallback.

It does **not** fill participant-level fields on the medical release form — only the
"Event Details" section at the top. Participants complete the rest themselves.

## Dependencies

| Dependency | Why |
|------------|-----|
| `pypdf >= 4.0` | Read PDF AcroForm fields; write filled output PDFs |
| `reportlab >= 4.0` | Retained for potential future overlay support; not actively used |
| `json`, `textwrap`, `argparse`, `pathlib` | stdlib — no additional installs needed |

## Public Interface (CLI)

| Flag | Behaviour |
|------|-----------|
| *(none)* | Run the full interview, save session JSON, attempt PDF fill |
| `--inspect` | Print all AcroForm field names found in both PDFs and exit |
| `--load <path>` | Load a previously saved session JSON and skip the interview |
| `--text-only` | Skip PDF writing; generate plain-text summary only |

## Interview Order and Flow

Questions are grouped into sections and presented in this order. The order is
intentional — administration fields appear first because they rarely change between
activities and are most likely to be pre-filled from defaults.

1. **Administration** — quorum selection (drives driver auto-suggestion), ward, stake,
   leader name/phone/email, other supervisors
2. **Transportation** — private vehicles (driver names auto-suggested from quorum
   selection), vehicle compliance yes/no questions, commercial bus option
3. **Event Basics** — event name, dates, location
4. **Event Description** — activity description, gospel purpose, special needs
5. **Budget** — cost, funding sources
6. **Itinerary** — travel to/from, date, miles, meals
7. **Lodging** — facility name and phone

## Personal Defaults (`my_defaults.json`)

If `my_defaults.json` exists at the project root, `load_defaults()` reads it at
startup and passes values to `collect_event_info()` as pre-filled answers. The user
presses Enter to accept or types over the default.

`defaults_template.json` is the tracked, shareable version. Copy it to
`my_defaults.json` to get started; `my_defaults.json` is gitignored.

### Supported keys

| Key | Type | Purpose |
|-----|------|---------|
| `ward` | string | Ward or branch name |
| `stake` | string | Stake name |
| `leader_name` | string | Event leader's name |
| `leader_phone` | string | Leader's phone |
| `leader_email` | string | Leader's email |
| `other_supervisors` | string | Comma-separated names (e.g. quorum specialists) |
| `travel_from` | string | Default departure location |
| `quorum_drivers` | object | Maps quorum name → driver name (see below) |
| `use_private_vehicles` | bool | Default for private vehicle prompt |
| `vehicles_ok` | bool | Default for vehicle condition prompt |
| `drivers_licensed` | bool | Default for license prompt |
| `drivers_responsible` | bool | Default for responsible adult prompt |
| `drivers_insured` | bool | Default for insurance prompt |
| `use_commercial` | bool | Default for commercial transport prompt |

### `quorum_drivers` structure

```json
"quorum_drivers": {
  "Deacons":  "Driver Name",
  "Teachers": "Driver Name",
  "Priests":  "Driver Name"
}
```

## Quorum Selection (`ask_quorums`)

Presents a numbered list of `QUORUM_OPTIONS = ["Deacons", "Teachers", "Priests"]`
with each quorum's default driver shown inline (if present in defaults). The user
enters comma-separated numbers (e.g. `1,3`).

The selection does three things:
1. Sets `data["selected_quorums"]` — the list of chosen quorum names
2. Suggests an organization label (e.g. `"Deacons & Priests"`) for the form field,
   which the user can edit
3. Auto-populates `driver_names` by joining the mapped drivers from `quorum_drivers`

To add a new quorum, add it to `QUORUM_OPTIONS` at the module level and add a
corresponding entry to `quorum_drivers` in `my_defaults.json`.

## Character Limits (`FIELD_LIMITS`)

Character limits are approximate, based on visual inspection of the filled PDF output.
The `ask()` helper enforces them: if input exceeds the limit, the user is shown a
shortened version and asked whether to accept it.

### Event and Activity Plan

| Field key | Limit | Form label |
|-----------|-------|------------|
| `event_location` | 60 | Location of event |
| `event_dates` | 40 | Date(s) of event |
| `event_description` | 400 | Describe event and activities (~4–5 lines) |
| `gospel_purpose` | 350 | Gospel-centered purpose (~3–4 lines) |
| `special_needs` | 120 | Special needs of participants (no AcroForm field — text only) |
| `estimated_cost` | 20 | Estimated cost |
| `organization` | 40 | Organization |
| `ward` | 50 | Ward or branch |
| `stake` | 50 | Stake |
| `leader_name` | 60 | Event or activity leader(s) |
| `leader_phone` | 20 | Telephone number |
| `other_supervisors` | 100 | Other supervisors or chaperones |
| `driver_names` | 100 | Drivers' names |
| `bus_company` | 60 | Bus company name |
| `travel_to` | 60 | Travel to |
| `travel_from` | 60 | Travel from |
| `travel_date` | 20 | Date (itinerary row) |
| `miles_one_way` | 10 | Miles (one way) |
| `num_meals` | 10 | Number of meals being planned |
| `lodging_facility` | 60 | Lodging facility |
| `lodging_phone` | 20 | Telephone number (lodging) |

### Permission and Medical Release — Event Details section only

| Field key | Limit | Form label |
|-----------|-------|------------|
| `event_name` | 80 | Event |
| `event_dates` | 40 | Date(s) of event |
| `event_description_short` | 100 | Describe event and activities (~1 line visible) |
| `ward` | 50 | Ward |
| `stake` | 50 | Stake |
| `leader_name` | 60 | Event or activity leader |
| `leader_phone` | 20 | Leader's phone number |
| `leader_email` | 60 | Leader's email |

Note: `event_description_short` is stored separately in the session JSON from
`event_description`. The medical release form's description box is significantly
smaller than the event plan's — visually ~1 line (~130 chars max). Target ~97 chars.

## PDF Filling Strategy

### Primary — AcroForm (`fill_pdf_acroform`)

`pypdf` reads the PDF's AcroForm dictionary. If fields are present, `PdfWriter`
writes filled values to a new file in `output/`. The source PDF is never modified.

**Field name mappings** (confirmed via `--inspect` on 2026-04-06):
- `map_event_plan_fields(data)` → `event_and_activity_plan.pdf`
- `map_medical_form_fields(data)` → Event Details section of the medical release

### Checkbox and radio button handling

All yes/no and checkbox fields use PDF NameObject values (strings with a leading `/`).

**Yes/No radio groups** (Vehicle sound, Driver license, Driver responsible, Driver
insurance, Company licensed):
- `"/Yes"` — selects the Yes radio button
- `"/No"` — selects the No radio button
- `"/Off"` — leaves the group unselected (field not applicable)

**Source of funds** (Budget allowance / Annual fund-raiser / Other):
- Export values: `"/Budget"`, `"/fundRaiser"`, `"/Other"`
- Passed directly in the field values dict like any radio group
- pypdf sets both the parent `/V` and each kid's `/AS` automatically
- Only one source can be selected at a time (radio group behavior in the PDF)
- Priority order when multiple are True: Budget > Fund-raiser > Other

**`_fix_checkbox_group(writer, field_name, on_states)`** — sets both the widget kid's
`/AS` (appearance state) AND the parent field's `/V` (value) to the on-state. This is
necessary for macOS Preview, which requires parent `/V` to be set for checkboxes to
render as checked. Called from `fill_pdf_acroform()` when `checkbox_groups` is passed
(which it always is for the Event and Activity Plan).

### Fallback — Text Summary (`generate_text_summary`)

If no AcroForm fields are detected, the script writes a plain-text file to
`output/<slug>_form_data_<timestamp>.txt`. Each field is shown with its character
limit so the user knows how much to type when filling the form manually.

### Session JSON

All collected data is saved to `output/session_<timestamp>.json` regardless of fill
method. Use `--load <path>` to reload without re-answering questions (useful for
reprints or corrections).

## Key Data Structures

| Variable | Type | Description |
|----------|------|-------------|
| `data` | `dict` | All collected interview answers; keys match `FIELD_LIMITS` |
| `defaults` | `dict` | Loaded from `my_defaults.json`; passed into `collect_event_info()` |
| `selected_quorums` | `list[str]` | Quorums chosen during `ask_quorums()`; stored in `data` |
| `event_description_short` | `str` | ~97-char version of description for medical release form |
| `FIELD_LIMITS` | `dict` | Module-level map of field key → character limit |
| `QUORUM_OPTIONS` | `list[str]` | Module-level ordered list of available quorums |

## Known Constraints and Gotchas

- **"Special needs of participants"** has no AcroForm field in `event_and_activity_plan.pdf`
  despite being visible on the form. The value is collected and stored in the session
  but cannot be filled programmatically — it must be entered manually on the event plan.
- **Signature fields** are not filled; they require physical signatures.
- **Font fallback** — pypdf warns `Font dictionary for /ZoramldsLat not found; defaulting
  to Helvetica`. This is expected: the LDS form uses a proprietary font not embedded in
  pypdf's font list. Output text is readable but won't match the form's original typeface.
- **"No fields to update on this page"** warnings from pypdf on page 2 of each PDF are
  expected — page 2 is guidelines/conduct text with no fillable fields.
- **PDF viewer checkbox rendering** — Different viewers have different requirements.
  VSCode respects `/AS` (appearance state); macOS Preview requires parent field `/V`
  (value) to be set for checkboxes to render. The script sets both to ensure
  compatibility across viewers.
- **Python 3.9+** — `from __future__ import annotations` is required for `dict | None`
  syntax on Python 3.9. Without it, the script raises `TypeError` at import time.

## Rejected Approaches

- **`reportlab` coordinate overlay** — considered for filling non-fillable PDFs by
  drawing text at hardcoded (x, y) positions. Rejected for initial version because
  accurate coordinates require visual iteration with a running script. Text summary
  is a sufficient fallback.
- **`auto_regenerate=True` and `flatten=True`** — both regenerate appearance streams
  for form fields. This causes pypdf to substitute fonts using its own logic, creating
  a ghost/double-text rendering where the new text overlays the original. Rejected in
  favor of `auto_regenerate=False` and setting parent `/V` directly.

## Open Issues / To-Do

- "Special needs of participants" field on the Event and Activity Plan has no AcroForm
  entry — consider whether a coordinate overlay is worth adding for this field alone
- `event_description_short` is currently written manually per activity; consider
  auto-truncating from `event_description` at the 100-char limit if no short version
  is provided
- Font blurriness in macOS Preview is due to pypdf's Helvetica fallback when the
  original LDS font (`ZoramldsLat`) is not available. This is acceptable for local
  use (text is readable); could be revisited if font quality becomes important
