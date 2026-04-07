#!/usr/bin/env python3
"""
LDS Outdoor Activity Form Filler
Collects event details through a minimal interview and fills two official LDS forms:
  - Event and Activity Plan
  - Permission and Medical Release (event details section only)

Usage:
    python activity_planner.py               # Run interactive interview
    python activity_planner.py --inspect     # Print PDF field names and exit
    python activity_planner.py --load <f>    # Load a saved session JSON
    python activity_planner.py --text-only   # Generate text summary, skip PDF writing
"""

from __future__ import annotations

import argparse
import json
import sys
import textwrap
from datetime import datetime
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
OUTPUT_DIR = SCRIPT_DIR / "output"
EVENT_PLAN_PDF = SCRIPT_DIR / "event_and_activity_plan.pdf"
MEDICAL_FORM_PDF = SCRIPT_DIR / "2017_parental_or_guardian_permission_medical_release.pdf"
DEFAULTS_FILE = SCRIPT_DIR / "my_defaults.json"   # gitignored — personal reuse data

# ---------------------------------------------------------------------------
# Character limits for each field (approximate — based on form box sizes).
# Used to warn the user when input is too long for a field.
# ---------------------------------------------------------------------------
FIELD_LIMITS = {
    "event_name":          80,
    "event_dates":         40,
    "event_location":      60,
    "event_description":  400,
    "gospel_purpose":     350,
    "special_needs":      120,
    "estimated_cost":      20,
    "organization":        40,
    "ward":                50,
    "stake":               50,
    "leader_name":         60,
    "leader_phone":        20,
    "leader_email":        60,
    "other_supervisors":  100,
    "driver_names":       100,
    "bus_company":         60,
    "travel_to":           60,
    "travel_from":         60,
    "travel_date":         20,
    "miles_one_way":       10,
    "num_meals":           10,
    "lodging_facility":         60,
    "lodging_phone":            20,
    # Medical release — event description box is much smaller than the event plan's
    "event_description_short": 100,
}


# ---------------------------------------------------------------------------
# Personal defaults  (loaded from my_defaults.json when present)
# ---------------------------------------------------------------------------

def load_defaults() -> dict:
    """
    Load personal defaults from my_defaults.json if it exists.
    The file is gitignored — copy defaults_template.json to get started.
    Returns an empty dict if the file is absent or unreadable.
    """
    if DEFAULTS_FILE.exists():
        try:
            data = json.loads(DEFAULTS_FILE.read_text(encoding="utf-8"))
            print(f"  (Defaults loaded from {DEFAULTS_FILE.name})")
            return data
        except (json.JSONDecodeError, OSError) as exc:
            print(f"  Warning: could not read {DEFAULTS_FILE.name}: {exc}")
    return {}


# ---------------------------------------------------------------------------
# Dependency check
# ---------------------------------------------------------------------------

def check_dependencies():
    missing = []
    try:
        import pypdf  # noqa: F401
    except ImportError:
        missing.append("pypdf")
    try:
        import reportlab  # noqa: F401
    except ImportError:
        missing.append("reportlab")
    if missing:
        print(f"\nMissing required packages: {', '.join(missing)}")
        print(f"Install with:  pip install {' '.join(missing)}\n")
        sys.exit(1)


# ---------------------------------------------------------------------------
# Interview helpers
# ---------------------------------------------------------------------------

def ask(prompt, default=None, required=True, field_key=None):
    """Prompt the user for a single value. Warns if over the character limit."""
    hint = f" [{default}]" if default else ""
    while True:
        raw = input(f"  {prompt}{hint}: ").strip()
        value = raw if raw else (default or "")
        if not value and required:
            print("    (required — please enter a value)")
            continue
        if field_key and value and field_key in FIELD_LIMITS:
            limit = FIELD_LIMITS[field_key]
            if len(value) > limit:
                print(f"    Warning: {len(value)} chars entered; form box holds ~{limit}.")
                print(f"    Shortened version: {value[:limit]}")
                keep = input("    Use shortened version? [Y/n]: ").strip().lower()
                if keep != "n":
                    value = value[:limit]
        return value


def ask_yn(prompt, default=True):
    """Prompt for yes/no. Returns bool."""
    hint = "Y/n" if default else "y/N"
    raw = input(f"  {prompt} [{hint}]: ").strip().lower()
    if not raw:
        return default
    return raw.startswith("y")


def section(title):
    print(f"\n{'─' * 50}")
    print(f"  {title}")
    print(f"{'─' * 50}")


# ---------------------------------------------------------------------------
# Quorum selection
# ---------------------------------------------------------------------------

QUORUM_OPTIONS = ["Deacons", "Teachers", "Priests"]


def ask_quorums(defaults: dict) -> tuple[list, str]:
    """
    Multi-select prompt for Aaronic Priesthood quorums.
    Shows the default driver for each quorum (from my_defaults.json) as a hint.
    Returns (selected_quorum_list, organization_string_for_form).
    """
    quorum_drivers = defaults.get("quorum_drivers", {})

    print("\n  Which quorum(s) are participating?")
    for i, q in enumerate(QUORUM_OPTIONS, 1):
        driver_hint = f"  → driver: {quorum_drivers[q]}" if q in quorum_drivers else ""
        print(f"    {i}. {q}{driver_hint}")
    print("    Enter number(s) separated by commas, e.g. 1  or  1,3")
    print("    Press Enter to skip / enter manually.")

    raw = input("  Selection: ").strip()
    selected = []
    for part in raw.split(","):
        try:
            idx = int(part.strip()) - 1
            if 0 <= idx < len(QUORUM_OPTIONS):
                q = QUORUM_OPTIONS[idx]
                if q not in selected:
                    selected.append(q)
        except ValueError:
            pass

    org_string = " & ".join(selected)
    return selected, org_string


# ---------------------------------------------------------------------------
# Interview
# ---------------------------------------------------------------------------

def collect_event_info(defaults: dict | None = None):
    if defaults is None:
        defaults = {}

    print("\n" + "=" * 60)
    print("  LDS Outdoor Activity Form Filler")
    print("  Answers pre-fill both official Church forms.")
    print("=" * 60)
    print("\nPress Enter to accept a [default]. Required fields are marked.")
    print("Long answers will be flagged if they exceed the form's box size.\n")

    data = {}

    # ── Administration ──────────────────────────────────────────────────────
    # Collected first — most fields have personal defaults and rarely change.
    section("Administration")

    selected_quorums, org_string = ask_quorums(defaults)
    data["selected_quorums"] = selected_quorums
    data["organization"] = ask(
        "Organization label for form",
        default=org_string or defaults.get("organization", ""),
        required=False, field_key="organization",
    )
    data["ward"]  = ask("Ward or branch name", default=defaults.get("ward", ""),
                        required=True, field_key="ward")
    data["stake"] = ask("Stake name", default=defaults.get("stake", ""),
                        required=True, field_key="stake")
    data["leader_name"]  = ask("Event leader's full name",
                               default=defaults.get("leader_name", ""),
                               required=True, field_key="leader_name")
    data["leader_phone"] = ask("Leader's phone",
                               default=defaults.get("leader_phone", ""),
                               required=True, field_key="leader_phone")
    data["leader_email"] = ask("Leader's email",
                               default=defaults.get("leader_email", ""),
                               required=False, field_key="leader_email")
    data["other_supervisors"] = ask(
        "Other supervisors / chaperones  (comma-separated, or blank)",
        default=defaults.get("other_supervisors", ""),
        required=False, field_key="other_supervisors",
    )

    # ── Transportation ──────────────────────────────────────────────────────
    # Follows Administration so driver names can be derived from quorum selection.
    section("Transportation — Private Vehicles")
    data["use_private_vehicles"] = ask_yn("Using private vehicles?",
                                          default=defaults.get("use_private_vehicles", True))
    if data["use_private_vehicles"]:
        # Auto-suggest drivers from quorum → driver mapping in defaults
        quorum_drivers = defaults.get("quorum_drivers", {})
        suggested = [quorum_drivers[q] for q in selected_quorums if q in quorum_drivers]
        driver_default = ", ".join(suggested) if suggested else defaults.get("driver_names", "")

        data["driver_names"] = ask("Drivers' names  (comma-separated)",
                                   default=driver_default, required=True, field_key="driver_names")
        data["vehicles_ok"]         = ask_yn("All vehicles in sound operating condition?",
                                             default=defaults.get("vehicles_ok", True))
        data["drivers_licensed"]    = ask_yn("All drivers have a current driver's license?",
                                             default=defaults.get("drivers_licensed", True))
        data["drivers_responsible"] = ask_yn("All drivers are responsible adults?",
                                             default=defaults.get("drivers_responsible", True))
        data["drivers_insured"]     = ask_yn("All drivers have automobile liability insurance?",
                                             default=defaults.get("drivers_insured", True))
    else:
        for k in ("driver_names", "vehicles_ok", "drivers_licensed", "drivers_responsible", "drivers_insured"):
            data[k] = "" if k == "driver_names" else None

    section("Transportation — Commercial (Bus)")
    data["use_commercial"] = ask_yn("Using commercial transportation (bus)?",
                                    default=defaults.get("use_commercial", False))
    if data["use_commercial"]:
        data["bus_company"]  = ask("Bus company name", required=True, field_key="bus_company")
        data["bus_licensed"] = ask_yn("Company is currently licensed and insured as a passenger carrier?")
    else:
        data["bus_company"]  = ""
        data["bus_licensed"] = None

    # ── Event Basics ────────────────────────────────────────────────────────
    section("Event Basics")
    data["event_name"]     = ask("Event name / title", required=True, field_key="event_name")
    data["event_dates"]    = ask("Date(s) of event  (e.g. June 14–16, 2025)",
                                 required=True, field_key="event_dates")
    data["event_location"] = ask("Location of event", required=True, field_key="event_location")

    # ── Event Description ───────────────────────────────────────────────────
    section("Event Description")
    data["event_description"] = ask("Describe the event and activities (be specific)",
                                    required=True, field_key="event_description")
    data["gospel_purpose"]    = ask("Describe the gospel-centered purpose",
                                    required=True, field_key="gospel_purpose")
    data["special_needs"]     = ask("Special needs of participants",
                                    required=False, default="None", field_key="special_needs")

    # ── Budget ──────────────────────────────────────────────────────────────
    section("Budget")
    data["estimated_cost"]  = ask("Estimated cost  (e.g. $25/person)",
                                  required=True, field_key="estimated_cost")
    data["fund_budget"]     = ask_yn("Source: Budget allowance?", default=True)
    data["fund_fundraiser"] = ask_yn("Source: Annual fund-raiser?", default=False)
    data["fund_other"]      = ask("Source: Other  (leave blank if none)", required=False)

    # ── Itinerary ───────────────────────────────────────────────────────────
    section("Itinerary")
    data["travel_to"]     = ask("Travel to  (destination)", required=True, field_key="travel_to")
    data["travel_from"]   = ask("Travel from  (starting point)",
                                 default=defaults.get("travel_from", ""),
                                 required=True, field_key="travel_from")
    data["travel_date"]   = ask("Travel date", required=True, field_key="travel_date")
    data["miles_one_way"] = ask("Miles one way  (leave blank if unknown)",
                                required=False, field_key="miles_one_way")
    data["num_meals"]     = ask("Number of meals being planned", required=True, field_key="num_meals")

    # ── Lodging ─────────────────────────────────────────────────────────────
    section("Lodging")
    needs_lodging = ask_yn("Is there overnight lodging?", default=True)
    if needs_lodging:
        data["lodging_facility"] = ask("Lodging facility name", required=True, field_key="lodging_facility")
        data["lodging_phone"]    = ask("Lodging phone number", required=False, field_key="lodging_phone")
    else:
        data["lodging_facility"] = ""
        data["lodging_phone"]    = ""

    print("\n" + "=" * 60)
    print("  All information collected.")
    print("=" * 60)
    return data


# ---------------------------------------------------------------------------
# PDF field inspection
# ---------------------------------------------------------------------------

def inspect_pdf_fields(pdf_path: Path):
    from pypdf import PdfReader
    reader = PdfReader(str(pdf_path))
    fields = reader.get_fields()
    print(f"\n{'=' * 60}")
    print(f"  {pdf_path.name}")
    print(f"{'=' * 60}")
    if fields:
        print(f"  {len(fields)} fillable field(s) found:\n")
        for name, field in fields.items():
            ft   = field.get("/FT", "?")
            val  = field.get("/V", "")
            print(f"    Field name : '{name}'")
            print(f"    Type       : {ft}")
            print(f"    Current val: {val!r}")
            print()
    else:
        print("  No AcroForm fillable fields detected.")
        print("  The script will fall back to text-summary mode for this PDF.")
    return fields


# ---------------------------------------------------------------------------
# PDF filling via AcroForm
# ---------------------------------------------------------------------------

def _fix_checkbox_group(writer, field_name: str, on_states: set):
    """
    Mark checkbox/radio button kids as checked by setting their /AS appearance state
    AND ensuring the parent /V value matches, which macOS Preview requires.

    on_states: set of AP /N key strings that should be checked,
               e.g. {'/Budget', '/fundRaiser'}
    """
    from pypdf.generic import NameObject

    for page in writer.pages:
        annots = page.get("/Annots")
        if not annots:
            continue
        for annot_ref in annots:
            annot_obj = annot_ref.get_object()
            parent_ref = annot_obj.get("/Parent")
            if not parent_ref:
                continue
            parent_obj = parent_ref.get_object()
            if parent_obj.get("/T") != field_name:
                continue

            # Get the on-state from this kid's appearance stream
            ap = annot_obj.get("/AP")
            if not ap:
                continue
            n = ap.get("/N")
            if not n or not hasattr(n, "keys"):
                continue
            on_key = next((k for k in n.keys() if k != "/Off"), None)
            if not on_key:
                continue

            # If this kid's on-state is in on_states, mark it as checked
            if on_key in on_states:
                annot_obj[NameObject("/AS")] = NameObject(on_key)
                # Also set parent /V so viewers like macOS Preview recognize it
                parent_obj[NameObject("/V")] = NameObject(on_key)
            else:
                annot_obj[NameObject("/AS")] = NameObject("/Off")


def fill_pdf_acroform(
    template_path: Path,
    output_path: Path,
    field_values: dict,
    checkbox_groups: dict | None = None,
) -> bool:
    """
    Fill AcroForm fields and write to output_path.

    checkbox_groups: optional {field_name: set_of_on_state_strings} for
    grouped checkboxes that require direct /AS manipulation, e.g.:
        {'Source of funds': {'/Budget', '/fundRaiser'}}
    Returns True on success, False if no fields were found.
    """
    from pypdf import PdfReader, PdfWriter

    reader = PdfReader(str(template_path))
    if not reader.get_fields():
        return False

    writer = PdfWriter()
    writer.append(reader)

    for page in writer.pages:
        # auto_regenerate=False: do not regenerate appearance streams.
        # This avoids font substitution artifacts (double-text, blurriness).
        # Rely on the original form's appearance stream and just update field values.
        writer.update_page_form_field_values(page, field_values, auto_regenerate=False)

    if checkbox_groups:
        for field_name, on_states in checkbox_groups.items():
            if on_states:  # only call if there are states to set
                _fix_checkbox_group(writer, field_name, on_states)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "wb") as fh:
        writer.write(fh)
    return True


# ---------------------------------------------------------------------------
# Field-name mappings
# These map our collected keys → the actual AcroForm field names in the PDF.
# Run `--inspect` to see the real field names; update these dicts to match.
# ---------------------------------------------------------------------------

def _yn(value):
    """Convert bool/None to PDF radio button name object value.
    '/Yes' and '/No' match the AP state names found via --inspect.
    '/Off' leaves the button group unselected (e.g. field not applicable).
    """
    if value is True:
        return "/Yes"
    if value is False:
        return "/No"
    return "/Off"


def map_event_plan_fields(data: dict) -> dict:
    """
    Returns a {pdf_field_name: value} dict for the Event and Activity Plan.
    Field names confirmed via --inspect on 2026-04-06.
    Checkbox fields (Vehicle sound, Driver license, etc.) use "Yes" / "Off".
    "Source of funds" is a /Btn group — individual checkbox values not yet mapped;
    use funds_other text field for any non-standard source.
    Note: "Special needs of participants" has no AcroForm field in this PDF.
    """
    return {
        # Event Information
        "Location of event":             data.get("event_location", ""),
        "Dates of event":                data.get("event_dates", ""),
        "Event description":             data.get("event_description", ""),
        "Gospel purpose":                data.get("gospel_purpose", ""),
        "Estimated cost":                data.get("estimated_cost", ""),
        # Source of funds: radio-style group — pass primary source as a named value.
        # pypdf handles kids' /AS and parent /V automatically (same as yes/no groups).
        # Priority: Budget > Fund-raiser > Other.
        "Source of funds":              (
            "/Budget"     if data.get("fund_budget")     else
            "/fundRaiser" if data.get("fund_fundraiser") else
            "/Other"      if data.get("fund_other")      else "/Off"
        ),
        "funds_other":                   data.get("fund_other", ""),
        # Administration
        "Organization":                  data.get("organization", ""),
        "Ward or branch":                data.get("ward", ""),
        "Stake":                         data.get("stake", ""),
        "Event or activity leaders":     data.get("leader_name", ""),
        "Telephone number":              data.get("leader_phone", ""),
        "Other supervisors or chaperones": data.get("other_supervisors", ""),
        # Transportation — private vehicles
        "Drivers names":                 data.get("driver_names", ""),
        "Vehicle sound":                 _yn(data.get("vehicles_ok")),
        "Driver license":                _yn(data.get("drivers_licensed")),
        "Driver responsible":            _yn(data.get("drivers_responsible")),
        "Driver insurance":              _yn(data.get("drivers_insured")),
        # Transportation — commercial
        "Bus company name":              data.get("bus_company", ""),
        "Company licensed":              _yn(data.get("bus_licensed")),
        # Itinerary
        "Travel to":                     data.get("travel_to", ""),
        "Travel from":                   data.get("travel_from", ""),
        "Date":                          data.get("travel_date", ""),
        "Miles one way":                 data.get("miles_one_way", ""),
        "Number of meals being planned": data.get("num_meals", ""),
        "Lodging facility":              data.get("lodging_facility", ""),
        "Telephone number_2":            data.get("lodging_phone", ""),
    }


def map_medical_form_fields(data: dict) -> dict:
    """
    Returns a {pdf_field_name: value} dict for the Permission and Medical Release form.
    Only fills the "Event Details" section — participants complete the rest themselves.
    Field names confirmed via --inspect on 2026-04-06.
    Uses event_description_short (if present) since this form's box is smaller (~300 chars).
    """
    description = data.get("event_description_short") or data.get("event_description", "")
    return {
        "Event":                                    data.get("event_name", ""),
        "Dates of event":                           data.get("event_dates", ""),
        "Event description":                        description,
        "Ward":                                     data.get("ward", ""),
        "Stake":                                    data.get("stake", ""),
        "Event or activity leader":                 data.get("leader_name", ""),
        "Event or activity leaders phone number":   data.get("leader_phone", ""),
        "Event or activity leaders email":          data.get("leader_email", ""),
    }


# ---------------------------------------------------------------------------
# Text-summary fallback
# ---------------------------------------------------------------------------

def wrap(text, width=70, indent="    "):
    """Wrap long text for the summary file."""
    return textwrap.fill(str(text), width=width, subsequent_indent=indent)


def generate_text_summary(data: dict, output_path: Path):
    """
    Writes a structured plain-text file with all form values.
    Used when the PDFs do not have fillable AcroForm fields.
    """
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        "LDS OUTDOOR ACTIVITY — FORM DATA SUMMARY",
        f"Generated: {now}",
        "",
        "Transfer these values into the printed PDF forms.",
        "Character limits shown as [max N chars].",
        "",
        "=" * 65,
        "FORM 1 — EVENT AND ACTIVITY PLAN",
        "=" * 65,
        "",
        "EVENT INFORMATION",
        f"  Location of event [~60]:    {data.get('event_location', '')}",
        f"  Date(s) of event  [~40]:    {data.get('event_dates', '')}",
        "",
        f"  Describe event and activities [~400 chars]:",
        wrap(data.get("event_description", ""), indent="      "),
        "",
        f"  Gospel-centered purpose [~350 chars]:",
        wrap(data.get("gospel_purpose", ""), indent="      "),
        "",
        f"  Special needs [~120]:       {data.get('special_needs', '')}",
        f"  Estimated cost [~20]:       {data.get('estimated_cost', '')}",
        f"  Source of funds:",
    ]

    if data.get("fund_budget"):     lines.append("    [x] Budget allowance")
    if data.get("fund_fundraiser"): lines.append("    [x] Annual fund-raiser")
    if data.get("fund_other"):      lines.append(f"    [x] Other: {data['fund_other']}")

    lines += [
        "",
        "ADMINISTRATION",
        f"  Organization [~40]:         {data.get('organization', '')}",
        f"  Ward or branch [~50]:       {data.get('ward', '')}",
        f"  Stake [~50]:                {data.get('stake', '')}",
        f"  Event leader [~60]:         {data.get('leader_name', '')}",
        f"  Telephone [~20]:            {data.get('leader_phone', '')}",
        f"  Other supervisors [~100]:   {data.get('other_supervisors', '')}",
        "",
        "TRANSPORTATION — PRIVATE VEHICLES",
    ]

    if data.get("use_private_vehicles"):
        lines += [
            f"  Drivers' names [~100]:      {data.get('driver_names', '')}",
            f"  Vehicles in sound condition: {_yn(data.get('vehicles_ok'))}",
            f"  Drivers licensed:            {_yn(data.get('drivers_licensed'))}",
            f"  Drivers responsible adults:  {_yn(data.get('drivers_responsible'))}",
            f"  Drivers insured:             {_yn(data.get('drivers_insured'))}",
        ]
    else:
        lines.append("  (not applicable)")

    lines += ["", "TRANSPORTATION — COMMERCIAL"]
    if data.get("use_commercial"):
        lines += [
            f"  Bus company [~60]:           {data.get('bus_company', '')}",
            f"  Licensed and insured:        {_yn(data.get('bus_licensed'))}",
        ]
    else:
        lines.append("  (not applicable)")

    lines += [
        "",
        "ITINERARY",
        f"  Travel to [~60]:            {data.get('travel_to', '')}",
        f"  Travel from [~60]:          {data.get('travel_from', '')}",
        f"  Travel date [~20]:          {data.get('travel_date', '')}",
        f"  Miles one way [~10]:        {data.get('miles_one_way', '')}",
        f"  Number of meals [~10]:      {data.get('num_meals', '')}",
        f"  Lodging facility [~60]:     {data.get('lodging_facility', '')}",
        f"  Lodging phone [~20]:        {data.get('lodging_phone', '')}",
        "",
        "APPROVALS",
        "  Event leader's signature:   ________________________  Date: ________",
        "  Bishop's signature:         ________________________  Date: ________",
        "  Stake president's signature:________________________  Date: ________",
        "",
        "=" * 65,
        "FORM 2 — PERMISSION AND MEDICAL RELEASE",
        "  EVENT DETAILS SECTION (pre-fill this on each participant's copy)",
        "=" * 65,
        "",
        f"  Event [~80]:                {data.get('event_name', '')}",
        f"  Date(s) [~40]:              {data.get('event_dates', '')}",
        "",
        f"  Describe event [~300 chars]:",
        wrap(data.get("event_description", ""), indent="      "),
        "",
        f"  Ward [~50]:                 {data.get('ward', '')}",
        f"  Stake [~50]:                {data.get('stake', '')}",
        f"  Leader name [~60]:          {data.get('leader_name', '')}",
        f"  Leader phone [~20]:         {data.get('leader_phone', '')}",
        f"  Leader email [~60]:         {data.get('leader_email', '')}",
        "",
        "  (Participants complete Contact, Medical, and Permission sections",
        "   on their own individual copies of this form.)",
    ]

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines), encoding="utf-8")


# ---------------------------------------------------------------------------
# Session save / load
# ---------------------------------------------------------------------------

def save_session(data: dict) -> Path:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = OUTPUT_DIR / f"session_{ts}.json"
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")
    return path


def load_session(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# Output filename helper
# ---------------------------------------------------------------------------

def make_slug(data: dict) -> str:
    name = data.get("event_name", "event")
    slug = "".join(c if c.isalnum() else "_" for c in name.lower())[:25].strip("_")
    ts   = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"{slug}_{ts}"


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="LDS Outdoor Activity Form Filler",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--inspect",   action="store_true",
                        help="Print PDF field names and exit")
    parser.add_argument("--load",      metavar="SESSION_JSON",
                        help="Load a previously saved session file")
    parser.add_argument("--text-only", action="store_true",
                        help="Generate text summary only; do not attempt PDF filling")
    args = parser.parse_args()

    check_dependencies()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # --- Inspect mode -------------------------------------------------------
    if args.inspect:
        print("\nInspecting PDF forms for fillable fields …")
        inspect_pdf_fields(EVENT_PLAN_PDF)
        inspect_pdf_fields(MEDICAL_FORM_PDF)
        print("\nIf no fields were found, the PDFs are not fillable AcroForms.")
        print("The script will use text-summary mode instead.")
        print("\nIf fields were found, compare their names to the mapping")
        print("functions in activity_planner.py and adjust if needed.")
        return

    # --- Collect data -------------------------------------------------------
    if args.load:
        data = load_session(args.load)
        print(f"\nLoaded session: {args.load}")
    else:
        defaults = load_defaults()
        data = collect_event_info(defaults)

    session_path = save_session(data)
    print(f"\nSession saved → {session_path.name}")

    slug = make_slug(data)

    # --- Fill PDFs ----------------------------------------------------------
    if not args.text_only:
        from pypdf import PdfReader

        # Check whether the event plan PDF has fillable fields
        has_fields = bool(PdfReader(str(EVENT_PLAN_PDF)).get_fields())

        if has_fields:
            print("\nAcroForm fields detected — writing filled PDFs …")

            ep_out = OUTPUT_DIR / f"{slug}_event_plan.pdf"
            mr_out = OUTPUT_DIR / f"{slug}_medical_release.pdf"

            # For event plan, also ensure checkbox fields have parent /V set for macOS Preview
            checkbox_groups = {
                "Vehicle sound": {"/Yes"} if data.get("vehicles_ok") else {"/Off"},
                "Driver license": {"/Yes"} if data.get("drivers_licensed") else {"/Off"},
                "Driver responsible": {"/Yes"} if data.get("drivers_responsible") else {"/Off"},
                "Driver insurance": {"/Yes"} if data.get("drivers_insured") else {"/Off"},
                "Company licensed": {"/Yes"} if data.get("bus_licensed") else {"/Off"},
                "Source of funds": (
                    {"/Budget"} if data.get("fund_budget") else
                    {"/fundRaiser"} if data.get("fund_fundraiser") else
                    {"/Other"} if data.get("fund_other") else set()
                ),
            }
            ok1 = fill_pdf_acroform(EVENT_PLAN_PDF, ep_out, map_event_plan_fields(data), checkbox_groups)
            ok2 = fill_pdf_acroform(MEDICAL_FORM_PDF, mr_out, map_medical_form_fields(data))

            if ok1:
                print(f"  Event and Activity Plan  → output/{ep_out.name}")
            if ok2:
                print(f"  Medical Release (event details pre-filled) → output/{mr_out.name}")
            if ok1 or ok2:
                print("\n  Distribute the medical release copies to participants.")
                print("  They complete the Contact, Medical, and Permission sections.")
                print("  Signature lines require physical signatures — not filled by script.")
                return
            # If fill failed despite fields being detected, fall through to text
            print("\n  PDF fill attempt failed — falling back to text summary.")
        else:
            print("\nNo AcroForm fields detected in PDFs — generating text summary.")

    # --- Text summary fallback ----------------------------------------------
    summary_path = OUTPUT_DIR / f"{slug}_form_data.txt"
    generate_text_summary(data, summary_path)
    print(f"\nText summary → output/{summary_path.name}")
    print("Use this to fill the printed or on-screen PDF forms manually.")


if __name__ == "__main__":
    main()
