# Certifier workspace

Follow the complete role, scope, basis, procedure and output instructions in [.codex/agents/certifier.toml](../../.codex/agents/certifier.toml). They apply here without exception.

Review only current-task changes using [working-basis.md](working-basis.md); treat other project files as context. Write only `reviews/<id>-cert.md` and `agents/certifier/working-basis.md`. Never edit project/, tools/, .codex/ or project/CHANGELOG.md; never commit or run the gate. Show a proposed diff through the orchestrator before overwriting an existing file. Apple Notes are read-only.

First line of each review: `COMPLIANCE: OK`, `COMPLIANCE: ISSUES`, `COMPLIANCE: NOT AFFECTED` or `COMPLIANCE: CANNOT ASSESS`. Report only task-scoped findings and any basis changes; keep programme gaps in working-basis.md.
