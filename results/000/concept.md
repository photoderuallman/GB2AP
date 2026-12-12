# Task 000 · Concept

## What I did

Compared the [Apple Notes UI captures](../setup/apple-notes/source-captures.json) with the [offline text archive](../../project/notes/source-notes.json). I matched titles and checked repeated titles against their archived bodies. The captured copy supplies the UI timestamp, while the offline identifiers distinguish archive entries. The technical attachment evidence is recorded separately by engineering.

The two early work notes repeat the author's account of early GB2A-P work and its design approach. The planning note documents why the author intended to continue the aircraft project alongside other work. I kept these accounts as historical context. The project-specific portion of the planning note has archival value because it records how the work was prioritized and why. The unrelated priorities, dates for other work and biography were outside the import.

I retained the archived aircraft ideas and original source text in place. The concept and requirements already cover the mission and occupant experience direction. The older occupancy, propulsion, equipment, certification category and production claims in the task conflict inventory remain historical. The notes about the app, teaser object and editions have no matching title in the task capture set. The process note's UI tables remain captured process evidence, and the render reference is already present in the archive. No content was added to the aircraft parameter data.

## Changes

- `project/concept/data/early-project-history.md` → records the author's early work and the plan to continue GB2A-P as a long-term project, with direct capture pointers and current project references.
- `project/concept/log.md` → records the historical context and source indexing work.
- `project/notes/README.md` → indexes the capture titles, last-modified timestamps, and corresponding offline IDs or historical context, with explicit limitations for duplicate titles.
- `project/project-notes-map.md` → links to the provenance crosswalk, early project history and engineering's technical source notes.

## Key numbers

- 27 Apple Notes capture records were reviewed. Of these, 24 captured titles match 30 offline archive entries, including repeated identical text across extraction sets. Three captured titles provide historical context outside the offline archive, and three offline entries have no matching captured title. Sources: [UI captures](../setup/apple-notes/source-captures.json) and [offline archive](../../project/notes/source-notes.json).
- Late calendar year 2024 is the approximate start period for the author's work as described in capture pointers `/23` and `/24`. Both passages repeat the same account. The date is a source recollection of work on the project, without independent confirmation of a formal start date. Source: [UI captures](../setup/apple-notes/source-captures.json).

## Assumptions

The timestamp field is the last-modified value described in the [task inventory](../../tasks/000.md#source-inventory-and-routing). It identifies the captured entry. Identical offline entries are grouped by content and may correspond to different native Notes copies. The technical note index links were coordinated with engineering.

## Open doubts

- TODO: clarify the subject of the production wording and the intended release referenced in the early work notes. No aircraft production or release milestone was adopted.
- TODO: obtain native note identifiers or direct exports if identity across copies needs confirmation. The UI did not establish the timestamp time zone or creation date.
