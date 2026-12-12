# GB2A-P environment setup

## Scope
Setup only. project/ and Apple Notes remain unchanged. The existing project/CHANGELOG.md is gate-owned; no changelog was created. Ownership uses first-match effective ownership, with a shared fallback for the project root. Shared sections are documented in tools/ownership.tsv and each executive's instructions.

## Source routing
See tasks/000.md for every inspected live note, date, destination, candidate additions and conflicts. The original accessible captures are in results/setup/apple-notes/source-captures.json. Mixed notes are split: reference excerpts in knowledge, project assertions in task evidence. Do not import unrelated biography text into the aircraft baseline.

## TODO by agent
- concept: resolve ambiguous release/production claims, confirm whether historical planning belongs in the project archive, and preserve note provenance.
- engineer: establish seat-reference linear units and original source; create reviewed geometry and solver inputs when assigned; restore missing method references through a future task. FreeCAD is installed and invoked as freecadcmd through zsh -lic.
- designer: export and inspect cabin, windshield, engine and cockpit images; use reference-only material as such.
- economics: source and date the historical avionics estimate, identify its dollar currency, and obtain current supplier evidence before cost use.
- critic: confirm source imports do not silently promote historical ideas into current configuration; check shared-section edits and manifest coverage.
- certifier: confirm the supplied PDF’s applicable edition/basis; obtain the historical Notes PDF for source comparison; identify and obtain applicable means-of-compliance standards and any authority-agreed basis/special conditions. Those documents are not established by this setup. No compliance determination was made.

## Existing certification document
agents/certifier/knowledge/CS-23_Amendment_6_and_AMC___GM_to_CS-23_Issue_5__3_.pdf already existed and was preserved. The PDF title and cover confirm the named amendment/issue. Its cover is dated 13 April 2026; PDF metadata creation/modification timestamps are in May 2026. project/project-baseline.md labels the publication May 2026. This is a provenance discrepancy to retain for review, not a reason to edit project/. Applicability and whether this is the latest edition have not been established. A searchable text derivative is provided as cs23-local-pdf-text.txt; the original PDF controls layout and paragraph numbering. The historical Notes wrapper is not the regulation PDF itself.

## Manual work and missing sources
Attachments/images and the Notes PDF: needs manual export. Original screenshots, cockpit images and the seat drawing are not available as exported artifacts. Tags and note links are not attachments. Root knowledge-index.md and sources/ links referenced by project files are missing; project/ was not edited to repair them.

## Gate limitations retained from the exact user-supplied script
The script stages all project/ and proposals/ changes and commits the existing index as well. A manifest claims a path but cannot prove who wrote it. Shared-section ownership requires critic review. The script checks only the critic-line prefix and existence of a certifier file, not complete report validity. A no-change task is rejected. Orchestrator checks supplement the script; its content remains exactly as requested.

## Runtime and Git
Requested model identifiers and the user-specified config are installed as written; model availability and live named-agent launch are not verified by this setup. Never silently substitute models. project/ is untracked and requires the user's separate baseline-commit approval before task execution. Empty directories are local scaffolding and are not represented in Git unless they contain files. Pre-existing unrelated .DS_Store modifications are excluded from setup staging.

## Next step
After the project baseline is committed: Start a new session and tell the orchestrator: run task 000.
