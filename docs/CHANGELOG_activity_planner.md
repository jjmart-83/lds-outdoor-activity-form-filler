# CHANGELOG — activity_planner.py

---

## 2026-04-06 — macOS Preview checkbox rendering fix

**What changed:**

After generating the first live PDFs, discovered that checkboxes appeared blank in
macOS Preview despite appearing correctly in VSCode's PDF viewer. Root cause:
macOS Preview requires the parent field's `/V` value to be set for checkboxes to
render as checked; `/AS` alone is insufficient.

Solution:
1. `_fix_checkbox_group()` now sets both the widget kid's `/AS` (appearance state) 
   AND the parent field's `/V` (value) to the on-state key (e.g. `"/Yes"`, `"/Budget"`).
2. Build checkbox_groups mapping in `main()` for all yes/no fields plus Source of funds.
3. Call `fill_pdf_acroform()` with the checkbox_groups dict so `_fix_checkbox_group()` 
   is invoked after the standard `update_page_form_field_values()`.

Removed the `flatten` parameter attempt — flattening regenerates appearance streams
and causes font ghosting (double text, offset). Keeping `auto_regenerate=False` 
preserves the original form's font quality.

**Why:**
Different PDF viewers have different rendering requirements. VSCode respects `/AS`; 
macOS Preview requires `/V`. By setting both, the checkboxes now render correctly 
across viewers.

**Dead ends:**
- `flatten=True` — regenerates appearance streams to bake field values into the PDF.
  Side effect: pypdf regenerates the appearance stream for *all* fields using its own
  font substitution, creating a ghost/double-text effect. Abandoned.
- `auto_regenerate=True` — also causes font ghosting for the same reason. Keep False.

**Side effects:**
- `_fix_checkbox_group()` now expects parent `/V` to be mutable (it is).
- checkbox_groups parameter to `fill_pdf_acroform()` is now actively used in `main()`.

---

## 2026-04-06 — Field mapping corrections, checkbox fixes, defaults expansion

**What changed:**

1. **Python 3.9 compatibility** — added `from __future__ import annotations` so
   `dict | None` union type hints work on Python 3.9. Without this the script raised
   a `TypeError` at import time on the system's default Python.

2. **Field name mappings confirmed via `--inspect`** — both PDFs have AcroForm
   fillable fields. The actual internal names differed from initial guesses in several
   places. Updated `map_event_plan_fields()` and `map_medical_form_fields()`:

   | Old guess | Actual field name |
   |-----------|------------------|
   | `Date(s) of event` | `Dates of event` |
   | `Describe event and activities` | `Event description` |
   | `Describe gospel-centered purpose of event and activities` | `Gospel purpose` |
   | `Event or activity leader(s)` | `Event or activity leaders` |
   | `Drivers' names` | `Drivers names` |
   | `Miles (one way)` | `Miles one way` |
   | `Lodging telephone number` | `Telephone number_2` |
   | `Event or activity leader's phone number` | `Event or activity leaders phone number` |
   | `Event or activity leader's email` | `Event or activity leaders email` |

3. **Checkbox yes/no values** — `_yn()` updated to return `"/Yes"` / `"/No"` /
   `"/Off"` (PDF NameObject strings with leading slash). Plain `"Yes"` / `"No"` did
   not set the radio button state. `/Yes` and `/No` match the actual AP state names
   found via `--inspect` on the vehicle compliance fields.

4. **Source of funds checkbox group** — added `"Source of funds"` key to
   `map_event_plan_fields()` using the confirmed export values (`/Budget`,
   `/fundRaiser`, `/Other`). pypdf's `update_page_form_field_values` handles this
   group the same way as yes/no radio groups: sets parent `/V` and propagates `/AS`
   to each kid widget automatically.

5. **`_fix_checkbox_group` helper** — written as a direct `/AS` manipulation fallback
   for checkbox groups. Found to be unnecessary for "Source of funds" once the field
   was included in the standard field values dict. Retained in the codebase for future
   use with any truly independent multi-select checkbox groups that pypdf doesn't
   handle natively. `fill_pdf_acroform()` accepts an optional `checkbox_groups`
   parameter to invoke it.

6. **Medical release description limit** — `event_description_short` limit reduced
   from 300 to 100 characters. The "Event description" field on the medical release
   form visually displays only ~1 line (~130 chars maximum). A ~97-char version is
   stored in the session separately from the full event plan description.

7. **`travel_from` added to defaults** — `my_defaults.json` now includes
   `"travel_from": "Gage building"` so the departure location is pre-filled.
   `collect_event_info()` wires this through via `defaults.get("travel_from", "")`.

8. **`other_supervisors` default set** — `my_defaults.json` updated to
   `"other_supervisors": "Bro. Fackrell, Bro. Boyd"` (Aaronic Priesthood quorum
   specialists who regularly accompany outdoor activities).

**Why:**  
First live activity run ("Camping and Shed Hunting", April 17–18 2026) revealed all
of the above. The field name mismatches and checkbox value format were not discoverable
until `--inspect` was run on the actual PDFs. The medical release description limit
was not discoverable until the filled PDF was visually inspected.

**Dead ends:**  
- Direct `/AS` modification via `_fix_checkbox_group` — the in-memory change persisted
  (confirmed via debug re-fetch) but the checkbox still appeared blank in the written
  PDF. Root cause: PDF viewers determine checkbox state from the field's `/V` value,
  not `/AS` alone. Setting the field value through `update_page_form_field_values`
  (which sets both parent `/V` and kid `/AS`) is the correct approach.

**Side effects:**  
- `defaults_template.json` updated to include `travel_from` and `other_supervisors`
  keys with placeholder values.
- `my_defaults.json` updated with actual values for `travel_from` and
  `other_supervisors`.
- `FIELD_LIMITS` dict updated with `event_description_short: 100`.

---

## 2026-04-06 — Initial implementation

**What changed:**  
Created the script from scratch. Implements a conversational CLI interview that collects
event details, saves them as JSON, and attempts to fill both official LDS PDF forms via
`pypdf` AcroForm field writing. Falls back to a structured plain-text summary if the
PDFs do not contain fillable fields.

**Why:**  
The PDFs may or may not have AcroForm interactive fields (official Church forms are
sometimes fillable, sometimes not). The dual-path approach (AcroForm → text fallback)
makes the script work regardless, and the `--inspect` flag lets the user discover actual
field names so the mapping dicts can be corrected.

**Dead ends:**  
- Considered hardcoding (x, y) overlay coordinates with `reportlab` for non-fillable
  PDFs. Rejected for initial version because coordinate values require running and
  iterating the script visually, which can't be done without a display. Text summary
  is a sufficient first fallback; overlay can be added later if needed.

**Side effects:**  
None — new file, no existing code affected.

---
