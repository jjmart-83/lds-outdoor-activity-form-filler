# LDS Outdoor Activity Form Filler

A Python CLI that collects event details through a short interview and automatically
fills two official Church of Jesus Christ of Latter-day Saints outdoor activity forms:

- **Event and Activity Plan** — submitted to the bishop or stake president for approval
- **Permission and Medical Release** — distributed to participants; event details are
  pre-filled by the script and participants complete their personal and medical sections

Both forms are required for activities involving an overnight stay, travel outside the
local area, or higher than ordinary risk.

---

## Prerequisites

- Python 3.9 or later
- The two official PDF forms (included in this repository):
  - `event_and_activity_plan.pdf`
  - `2017_parental_or_guardian_permission_medical_release.pdf`

---

## One-Time Setup

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Copy the defaults template and fill in your ward's information
cp defaults_template.json my_defaults.json
# Edit my_defaults.json with your ward, stake, leader info, and driver assignments

# 3. Verify the PDFs have fillable fields on your system
python3 activity_planner.py --inspect
```

`my_defaults.json` is gitignored — your personal contact details stay local.

---

## Running for Each Activity

```bash
python3 activity_planner.py
```

The script walks through a short interview (~20 questions). Fields that are the same
every activity (ward, stake, leader, drivers) are pre-filled from your defaults — just
press Enter to accept. You only need to type the event-specific details.

### What the interview covers

| Section | Questions |
|---------|-----------|
| Administration | Quorum(s), ward, stake, leader, supervisors |
| Transportation | Private vehicle drivers (auto-suggested from quorum selection), compliance questions |
| Event Basics | Name, dates, location |
| Event Description | Activity description, gospel purpose, special needs |
| Budget | Cost, funding source |
| Itinerary | Travel to/from, date, miles, meals |
| Lodging | Facility name and phone |

### Quorum selection and driver auto-suggestion

At the start of the interview you select which Aaronic Priesthood quorum(s) are
participating. If you have quorum-to-driver mappings in `my_defaults.json`, the
corresponding drivers are suggested automatically:

```
  Which quorum(s) are participating?
    1. Deacons  → driver: Bro. Smith
    2. Teachers → driver: Bro. Jones
    3. Priests  → driver: Bishop Clark
  Selection: 1,2
```

Selecting `1,2` auto-fills the drivers field with `Bro. Smith, Bro. Jones`.

---

## Output

All files are written to the `output/` folder (gitignored).

| File | Purpose |
|------|---------|
| `<event>_event_plan_<timestamp>.pdf` | Filled Event and Activity Plan |
| `<event>_medical_release_<timestamp>.pdf` | Medical Release with event details pre-filled |
| `session_<timestamp>.json` | Saved interview answers |

### Reusing a previous session

To reprint or correct a previous activity without re-answering every question:

```bash
python3 activity_planner.py --load output/session_YYYYMMDD_HHMMSS.json
```

---

## Customizing Your Defaults (`my_defaults.json`)

| Key | What it pre-fills |
|-----|------------------|
| `ward` | Ward or branch name |
| `stake` | Stake name |
| `leader_name` | Event leader's name |
| `leader_phone` | Leader's phone number |
| `leader_email` | Leader's email address |
| `other_supervisors` | Comma-separated names of regular supervisors |
| `travel_from` | Default departure location (e.g. church building name) |
| `quorum_drivers` | Object mapping quorum → driver name |
| `vehicles_ok`, `drivers_licensed`, etc. | Vehicle compliance defaults (all `true`) |
| `use_commercial` | Whether commercial transport is the default (`false`) |

See `defaults_template.json` for the full structure with placeholder values.

---

## Other Options

```bash
# Generate a plain-text summary instead of filling the PDFs
python3 activity_planner.py --text-only

# Print the AcroForm field names found in each PDF
python3 activity_planner.py --inspect
```

---

## Notes

**Signatures** — The Approvals section on the Event and Activity Plan and the
participant permission signatures on the Medical Release require physical signatures.
The script leaves those fields blank.

**Font** — pypdf may display a warning about a missing LDS-specific font
(`ZoramldsLat`) and fall back to Helvetica. The text will be fully readable; it
simply won't match the form's original typeface.

**Fallback** — If the PDFs are not fillable on your system, use `--text-only`. The
script generates a plain-text file with all values and their character limits,
formatted for easy manual entry into the printed form.

**Medical release description** — The "Describe event and activities" box on the
medical release is much smaller than the same field on the event plan. The script
stores a shorter version (~97 chars) separately in the session JSON.

---

## Appendix — Developer Notes

### How PDF filling works

The script uses `pypdf` to write AcroForm field values. Two mapping functions
translate the collected data into `{field_name: value}` dicts:

- `map_event_plan_fields(data)` — Event and Activity Plan
- `map_medical_form_fields(data)` — Medical Release (Event Details section only)

Field names were confirmed by running `python3 activity_planner.py --inspect`.

Yes/No radio buttons use PDF NameObject values: `"/Yes"`, `"/No"`, `"/Off"`.
The Source of funds checkboxes use `"/Budget"`, `"/fundRaiser"`, `"/Other"`.

### Project documentation

This project follows the Claude Code documentation strategy described in
`Claude_Code_Project_Documentation_Guide.md`:

| File | Purpose |
|------|---------|
| `CLAUDE.md` | Auto-loaded project instructions for Claude Code |
| `docs/activity_planner.md` | Full component reference (interview flow, field mappings, gotchas) |
| `docs/CHANGELOG_activity_planner.md` | Per-change decision log |

### Adding a new default field

1. Add the key and value to `my_defaults.json`
2. Add a placeholder to `defaults_template.json`
3. Wire it into `collect_event_info()` via `defaults.get("key", "")`
4. Update the defaults table in `docs/activity_planner.md`
