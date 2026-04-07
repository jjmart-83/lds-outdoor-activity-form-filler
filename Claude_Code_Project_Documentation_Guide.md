# Claude Code Project Documentation Guide

This guide describes a documentation strategy for software projects that use Claude Code
(Anthropic's AI coding assistant). The goal is to give Claude enough context to act
correctly on the first attempt — avoiding reversions of deliberate design decisions,
re-introduction of fixed bugs, and silent deviation from project conventions.

Drop this file, and the files it describes, into any repository. `CLAUDE.md` at the
project root is automatically loaded by Claude Code at the start of every session.

---

## Contents

1. [Core Idea](#1-core-idea)
2. [File Structure](#2-file-structure)
3. [`CLAUDE.md`](#3-claudemd)
4. [Component Reference Files](#4-component-reference-files)
5. [Changelog Files](#5-changelog-files)
6. [User Guide](#6-user-guide)
7. [Workflow Rules — What Claude Must Follow](#7-workflow-rules--what-claude-must-follow)
8. [Template: `CLAUDE.md`](#8-template-claudemd)
9. [Template: Component Reference File](#9-template-component-reference-file)
10. [Template: Changelog Entry](#10-template-changelog-entry)
11. [Maintenance Checklist](#11-maintenance-checklist)

---

## 1. Core Idea

Git commit history records *what* changed. It does not record *why*, and it does not
capture dead ends, rationale, or constraints that are invisible in the final code.

Claude Code starting a new session has access to the current source files but not to
the reasoning behind them. Without that reasoning, it will:

- Silently revert a deliberate workaround that you already tried and rejected.
- Re-implement a utility function that already exists under a different name.
- Violate a naming or architectural convention that exists for a good reason.
- Undo a bug fix whose root cause is not obvious from the surrounding code alone.

This strategy closes that gap by maintaining three layers of prose documentation
alongside the code:

| Layer | Granularity | What it captures | When Claude reads it |
|-------|-------------|-----------------|----------------------|
| **Project instructions** (`CLAUDE.md`) | Whole project | Scope, conventions, file map, toolchain constraints | Every session, automatically |
| **Component reference files** (`component_name.md`) | One major system or subsystem | Full design intent, API, data model, rejected approaches | Before touching that system |
| **Changelog files** (`CHANGELOG_sourcefile.md`) | One individual source file | Chronological record of decisions and dead ends | Before modifying the file |

Together, these let Claude reconstruct enough project context to act correctly without
reading every source file from scratch.

---

## 2. File Structure

```
your-project/
├── CLAUDE.md                            ← Claude Code reads this automatically every session
├── docs/                                ← optional; all human-authored markdown
│   ├── component_a.md                   ← reference for a major system or subsystem
│   ├── component_b.md                   ← one .md per system/subsystem, not per source file
│   ├── CHANGELOG_source_file_1.md       ← one changelog per individual source file
│   ├── CHANGELOG_source_file_2.md       ← created the first time that source file is modified
│   └── CHANGELOG_source_file_3.md
├── README.md                            ← end-user documentation
├── src/
│   └── ...                              ← your code
└── Claude_Code_Project_Documentation_Guide.md   ← this file
```

You can keep the markdown files at the repository root instead of in `docs/` if you
prefer. The important thing is consistency: wherever you put them, `CLAUDE.md` must
tell Claude exactly where they are.

---

## 3. `CLAUDE.md`

This is the single most important file. **Claude Code automatically loads `CLAUDE.md`
from the project root at the start of every session** — no manual instruction needed.
Nested `CLAUDE.md` files in subdirectories are also loaded when Claude works in those
directories.

**It must contain:**

1. **What the project is** — one paragraph. What problem does it solve? Who uses it?
2. **Read-first file table** — a table of your component reference files with a
   one-line description of what each covers. Claude reads only what is relevant to the
   current task; this table tells it which file that is.
3. **How to run** — exact commands to install dependencies, run the project, and run
   tests. Claude uses these to verify its changes work.
4. **Coding conventions** — language version, toolchain, architectural patterns, naming
   rules, things you explicitly do *not* do.
5. **Documentation maintenance rules** — when to update the reference files and
   changelogs, and what triggers an update.
6. **Files / folders to ignore** — generated output directories, cache folders, backup
   files. Claude should not create, assume, or reference these.

**Keep it short.** Two to four pages. If it grows beyond that, move detail into the
component reference files and link to them here.

See [§8](#8-template-claudemd) for a fill-in-the-blanks template.

---

## 4. Component Reference Files

One markdown file per major system or subsystem — not one per individual source file.
A component reference file typically covers an entire coherent feature area that may
span several source files (e.g., the whole GUI, the data processing pipeline, the
authentication system). This is the authoritative source of truth for design intent
for that system.

**A component reference file covers:**

- **Purpose and scope** — what this component does and what it deliberately does *not* do.
- **Public interface** / API — function signatures, input/output types, events emitted,
  side effects.
- **Internal design** — key data structures, state variables, the flow through major
  operations. Enough detail that Claude can make a targeted edit without reading every line.
- **Dependencies** — which other modules, libraries, or external services it relies on.
- **Known constraints and gotchas** — things that look wrong but are intentional, platform
  quirks, performance considerations, and past bugs worth remembering.
- **Out-of-scope / rejected approaches** — brief notes on approaches that were considered
  and rejected, so they are not re-proposed.

**Naming:** `<system_name>.md` (e.g., `auth_service.md`, `data_pipeline.md`,
`main_window.md`). Use broad, descriptive names that reflect a feature area, not
one-to-one mappings to source file names.

See [§9](#9-template-component-reference-file) for a template.

---

## 5. Changelog Files

One `CHANGELOG_<source_file_name>.md` per **individual source code file** — named
directly after the file it tracks. Do not create changelogs in advance; create a
changelog the **first time you modify that file**, and populate it with the change
being made.

Entries are added chronologically, newest first.

**What a changelog entry captures:**

- **Date** (and version/commit, if useful).
- **What changed** — a brief description of the modification.
- **Why** — the reasoning behind the decision. This is the most valuable part.
- **Dead ends** — if you tried something that didn't work, record it. This prevents
  Claude (or another contributor) from trying the same failed approach.
- **Side effects** — anything else in the codebase that was affected.

**The critical rule:** Claude reads the relevant changelog *before* modifying a file,
and updates it *only after you confirm the change works*. This prevents the changelog
from accumulating entries for changes that were later reverted.

See [§10](#10-template-changelog-entry) for a template entry.

---

## 6. User Guide

If your project has an end-user-facing interface (GUI, CLI, API, web app), maintain a
`README.md` that describes what the tool does and how to use it — written for someone
who has never seen the code.

Claude must keep this in sync with the code: any user-visible behaviour change (new
option, renamed command, changed output, new workflow) triggers a `README.md` update
alongside the code change.

**Useful sections to include:**

- Getting started / prerequisites
- Core concepts and terminology
- Step-by-step workflows for the most common tasks
- Reference tables for controls, commands, or settings
- Output files: what is created, where, and what it contains
- A "Things That Are Easy to Forget" table for common gotchas

---

## 7. Workflow Rules — What Claude Must Follow

These rules are what make the documentation strategy effective. Include them verbatim
(or adapted) in your `CLAUDE.md`.

### Before modifying any file

1. **Check whether a `CHANGELOG_<name>.md` exists** for that file and read it if so.
   Read only the changelogs for files you are about to change — not all of them upfront.
2. **Check whether a component reference file exists** for the system or subsystem.
3. If either contradicts the current source, flag the discrepancy rather than silently
   following one or the other.

### During the change

4. **Use tools, not suggestions.** Claude Code has Write, Edit, Bash, and other tools.
   Make changes directly rather than producing code blocks for the human to copy-paste.
5. **Reuse what exists.** Check the reference file for what already exists before
   writing new code. Prefer extending existing utilities over re-implementing them.
6. **Verify the change works.** Run the relevant test or command via Bash and confirm
   success before considering the task done.

### After the change is confirmed working

7. **Update the component reference file** — remove any "planned / design only"
   sections that are now implemented; fold new behaviour into the appropriate sections.
8. **Add a changelog entry** to `CHANGELOG_<name>.md` (create it if it does not exist).
   Capture *why*, not just *what*.
9. **Update `README.md`** for any user-visible behaviour change.

### What never triggers a documentation update

10. Do **not** update reference files, changelogs, or the user guide until you
    explicitly confirm the change works. This keeps documentation in sync with
    verified, working code rather than speculative changes.

---

## 8. Template: `CLAUDE.md`

Copy this into `CLAUDE.md` at your project root and fill in the bracketed sections.

```markdown
# Claude Code — Project Instructions

## What this project is

[One paragraph: what problem does this project solve, who uses it, what are its main
subsystems or components?]

## Project structure

| File / folder | What it contains |
|---------------|-----------------|
| `src/component_a.py` | [One sentence] |
| `docs/component_a.md` | [Reference doc for component_a] |

## How to run

```bash
# Install dependencies
[install command]

# Run the project
[run command]

# Run tests
[test command]
```

## Read these docs before touching related code

| File | What it documents |
|------|-------------------|
| `docs/component_a.md` | [One sentence describing what this covers] |
| `docs/component_b.md` | [One sentence] |

These are the single source of truth for design intent. If they contradict the code,
flag it — don't silently follow either one.

## Changelog files — read before modifying, create if absent

Many source files have a companion `CHANGELOG_<name>.md` in `docs/`.

- **Before modifying any file**, check whether a changelog exists for it and read it.
- **Do not read every changelog upfront.** Only read the ones for files you are about
  to change.
- **If no changelog exists** for a file you are modifying, create one and add the
  first entry after the user confirms the change works.

## Coding conventions

- [Language version and runtime requirements]
- [Architectural pattern: e.g., "all state lives in a single top-level class"]
- [Naming conventions]
- [Dependency constraints: e.g., "only stdlib; no third-party packages"]
- [Things you explicitly do NOT do]

## Documentation maintenance rules

- **Do not update** reference files, changelogs, or `README.md` until the user
  confirms the feature works as expected.
- After confirmation, update the relevant reference file and add a changelog entry.
- Changelog entries should capture *why* decisions were made, not just *what* changed.

## Ignored (do not create or assume these exist)

- `[output directory]` — generated files
- `[cache directory]` — cached data
- `*.[bak/tmp]` — backup and temporary files
```

---

## 9. Template: Component Reference File

```markdown
# [Component Name]

> **Status:** [Active development / Stable / Deprecated]  
> **Source file(s):** [`src/component_name.ext`](../src/component_name.ext)  
> **Last reviewed:** [YYYY-MM-DD]

## Purpose

[One paragraph: what does this component do? What is its responsibility boundary?
What does it explicitly *not* do?]

## Dependencies

| Dependency | Why it is needed |
|------------|-----------------|
| [Library or module name] | [One-line reason] |

## Public Interface

### `functionOrMethodName(param1, param2)`

**Purpose:** [What it does]  
**Parameters:**

| Name | Type | Description |
|------|------|-------------|
| `param1` | `type` | [Description] |
| `param2` | `type` | [Description] |

**Returns:** `type` — [Description]  
**Side effects:** [File I/O, state mutation, events emitted, etc., or "none"]

## Internal Design

### Data Structures

| Variable / Property | Type | Description |
|--------------------|------|-------------|
| `internalVar` | `type` | [What it holds and why] |

### Key Flows

**[Flow name — e.g., "Initialisation", "Processing a request"]**

1. [Step 1]
2. [Step 2]
3. [Step 3]

## Known Constraints and Gotchas

- [Anything that looks wrong but is intentional]
- [Platform quirks, performance constraints, known edge cases]

## Rejected Approaches

- **[Approach name]** — tried [date]; abandoned because [reason]. Do not re-introduce.

## Open Issues / To-Do

- [Known limitations that are accepted for now]
```

---

## 10. Template: Changelog Entry

Add new entries at the **top** of the file (newest first).

```markdown
# CHANGELOG — [Source File Name]

---

## [YYYY-MM-DD] — [Short title of the change]

**What changed:**  
[1–3 sentences describing the modification.]

**Why:**  
[The reasoning. Why was this approach chosen? What problem did it solve?
If there were alternatives, briefly note why they were not chosen.]

**Dead ends (if any):**  
- Tried [approach X] first — did not work because [reason].
- Considered [approach Y] — rejected because [reason].

**Side effects:**  
[Other files or behaviours affected, or "none".]

---
```

---

## 11. Maintenance Checklist

Use this after every confirmed code change.

### Per change

- [ ] Changelog entry added to `CHANGELOG_<modified_file>.md` (create if absent)
- [ ] Component reference file updated for any new/changed interface or design decision
- [ ] `README.md` updated if any user-visible behaviour changed
- [ ] `CLAUDE.md` updated if new files were added that Claude should read, or if
      conventions changed

### Periodically (e.g., each milestone or release)

- [ ] Reference files reviewed for accuracy — code may have drifted from prose
- [ ] "Open Issues / To-Do" sections reviewed and pruned
- [ ] `CLAUDE.md` still accurately describes the project scope and conventions

---

## Why This Works

The strategy is effective because it separates three kinds of knowledge:

| Kind | Where it lives | How it ages |
|------|---------------|-------------|
| Current code state | Source files | Always current |
| Current design intent | Reference `.md` files | Updated on confirmation |
| Historical decisions and dead ends | `CHANGELOG_*.md` files | Append-only, never deleted |

Claude Code working within this system can answer "what should this function do?",
"what has already been tried?", and "what are the conventions?" without reading the
full codebase. It knows when to act and when to flag a discrepancy. And because
documentation is only updated after confirmation, it stays accurate rather than
accumulating speculative content.

The overall cost of maintenance is low: a changelog entry takes two to five minutes.
The payoff — not spending thirty minutes walking Claude back from a confidently wrong
change — outweighs that cost quickly.
