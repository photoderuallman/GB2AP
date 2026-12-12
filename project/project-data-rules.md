# Design data and change rules

This page defines how the orchestrator should handle changing technical data. It deliberately contains **no current GB2A-P mass, center of gravity, pitching-moment coefficient, geometry or solver result**. Those values depend on a configuration and analysis state that this knowledge base does not establish.

## Keep five kinds of statement separate

| Kind | Meaning | Example of storage |
| --- | --- | --- |
| Requirement | What the project must aim to do | [Project requirements](project-requirements.md), with approval and revision. |
| Candidate | A configuration or design option being compared | Versioned model or trade-study record. |
| Calculated value | A model output for specified inputs and conditions | Result file plus method, software version, mesh/model and uncertainty. |
| Measured value | Test or inspection observation | Raw data, calibration, conditions and report. |
| Approved configuration | A reviewed design baseline | Controlled release and change record. |

For each technical parameter, record at minimum: name and symbol, units and reference axes; configuration ID; operating or load condition; value or range; provenance; input/model revisions; calculation or measurement method; uncertainty; validation status; reviewer and approval; and the change that made the value applicable. A `C_m` value, for example, is meaningless without its reference point, reference chord, sign convention, Mach, lift/angle condition and geometry revision.

## Proposed records, to create when work begins

- **Parameter register:** one row per parameter *and applicable condition*, with a link to the authoritative analysis or test artifact. The register may be a CSV or database; it must not become a list of untraceable numbers.
- **Decision log:** question, options, evaluation criteria, evidence, decision maker, date and superseded decision.
- **Change log:** old/new requirement or configuration revision, reason, affected analyses and approvals.
- **Evidence matrix:** requirement → analysis/inspection/test → report revision → finding and open issue.
- **Model registry:** geometry, mesh, solver, scripts, assumptions and validation cases with immutable revisions.

The **GB2A-P AGENTIC STRUCTURE** Note calls for a parameter table and change log and requires approval for project-data changes unless already authorized in conversation. The orchestrator may prepare analyses and proposed changes, but should mark them **provisional** until the applicable review/approval occurs. Do not populate the register from old Notes' estimates, benchmark brochures or example solver cases.
