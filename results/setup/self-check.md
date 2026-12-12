# Setup self-check

- PASS: project file paths and SHA-256 contents unchanged against the pre-write snapshot.
- PASS: TOML parsing, requested model identifiers/efforts and concurrency setting match the user specification.
- PASS: literal paths in the orchestrator and agent instructions exist. Task-specific <id>, <tool> and glob paths are future output templates, not existing files.
- PASS: every existing project file and directory has one effective first-match owner; specific entries override the shared root fallback. This is not a claim that only one raw prefix matches.
- PASS: executive write areas and shared subject limits match the approved map; designer/reviewers have no project write permission.
- PASS: executive reports/manifests, designer/engineer handoff and review verdict formats are aligned.
- PASS: gate shell syntax and executable permission; script bytes match the prepared exact user-supplied script.
- PASS: fake-ID gate invocation returned `REJECTED: no critic review`; no commit, staging change or project content change occurred.
- BLOCKED pending user decision: project/ is untracked; commit its current state as a baseline before normal gate use.
- NOT VERIFIED: live custom-agent/model launch, regulatory PDF applicability, actual image/PDF attachments and aircraft solver cases.

## Ownership coverage
| Existing path | Effective owner | Winning entry |
| --- | --- | --- |
| project/ | shared | project/ |
| project/CHANGELOG.md | gate | project/CHANGELOG.md |
| project/aerodynamic-analysis-methods.md | engineer | project/aerodynamic-analysis-methods.md |
| project/concept/ | concept | project/concept/ |
| project/concept/data/ | concept | project/concept/ |
| project/concept/log.md | concept | project/concept/ |
| project/design/ | engineer | project/design/ |
| project/design/data/ | engineer | project/design/ |
| project/design/log.md | engineer | project/design/ |
| project/economics/ | economics | project/economics/ |
| project/economics/data/ | economics | project/economics/ |
| project/economics/log.md | economics | project/economics/ |
| project/engineering/ | engineer | project/engineering/ |
| project/engineering/analysis/ | engineer | project/engineering/ |
| project/engineering/data/ | engineer | project/engineering/ |
| project/engineering/geometry/ | engineer | project/engineering/ |
| project/engineering/log.md | engineer | project/engineering/ |
| project/notes/ | shared | project/notes/ |
| project/notes/README.md | shared | project/notes/ |
| project/notes/source-notes.json | shared | project/notes/ |
| project/project-baseline.md | shared | project/project-baseline.md |
| project/project-concept.md | concept | project/project-concept.md |
| project/project-data-rules.md | shared | project/project-data-rules.md |
| project/project-form-and-systems.md | engineer | project/project-form-and-systems.md |
| project/project-notes-map.md | shared | project/project-notes-map.md |
| project/project-requirements.md | shared | project/project-requirements.md |
| project/project-state.md | shared | project/project-state.md |
