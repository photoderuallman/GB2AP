# Task 008 engineering report

## What I did

Created the versioned task 008 converter and documented all revised qualification criteria. Audited the original diagnostic candidate, exercised the bounded sweptjet generation entry point, and ran the grid-evidence regression. The converter reads existing solver artifacts for solution-based criteria. No CFD was launched.

## Changes (path → what)

- `project/engineering/analysis/008/README.md` records requirement IDs, thresholds, choices, commands and input evidence.
- `project/engineering/analysis/008/avl_to_su2.py`, `avl_geometry.py`, `volume_mesh.py`, `wall_resolution.py` and `revised_surface.py` implement CAD generation, meshing, native geometry measurement and conditional publication.
- `project/engineering/analysis/008/mesh_quality.py`, `su2_mesh.py` and `check_sweptjet.py` measure native-cell quality, native topology and fixture geometry.
- `project/engineering/analysis/008/history_quality.py`, `flow_evidence.py`, `refinement_evidence.py` and `test_refinement_evidence.py` check solver evidence, with revised threshold regression cases.
- `project/engineering/analysis/008/sweptjet-diagnostic.audit.json` and `generation.mesh.json` document the bounded readback and production attempt.
- `project/engineering/log.md` records the technical change.

## Key numbers (unit + source)

- Existing diagnostic mesh has 104,358 cells, minimum dual orthogonality 7.894° and maximum neighbor size ratio 12,691,572.23 (dimensionless). Both fail. Source: `sweptjet-diagnostic.audit.json`.
- Complete prism columns contain 30 layers, and clearance is 101.00 reference chords. Those checks pass. Source: same readback.
- The generation preflight estimated at least 1,069,075 prisms before junction clipping for 35 layers, exceeding the default 120,000-cell budget before core generation. Source: `generation.mesh.json`. This estimate is a resource-policy trigger.
- The small native grid-pair regression passed with complete comparable evidence and rejected insufficient or mismatched artifacts. The synthetic data do not establish aircraft aerodynamic performance.

## Assumptions

Uses the full-model and sealed-control options. The far-field criterion uses 100 AVL reference chords. The TE crossing counts actual triangular facets along the shortest edge-connected route on a strip. The tip definition, wake sampling box, normalized angle metric and criteria for nearly zero force coefficients are explicit in the README. Existing task 006 source and numerical configuration remain the basis of comparison.

## Open doubts

No qualified new sweptjet mesh was generated. The default budget excludes a full production mesh at the requested layer, section and station counts. Full-size sweptjet generation remains outside the default workload budget. A bounded fixture exercises generation, native readback and reflection. The archived candidate fails geometry and quality checks. TODO: supply matching existing y+, complete steady history with whole-side loads, approved near-zero limits, and medium/fine grid evidence. Separate half-domain imports and open control gaps are unsupported. No certificate or aircraft performance conclusion follows.


## Round 2 corrections and evidence

- The varying rudder hinge crossed a wing-specific chord knot between fin stations. Restricting the shock knots to wings gives compatible corresponding fin wire edges. A CAD-only task 003 run confirmed the complete marker set before meshing ([CAD check](../../agents/engineer/work/008/r2/cad.log)).
- Equivalent opposite transfinite edges now share node counts across neighboring patches. Each source section has a dedicated first interval at 0.00075 local chord. A wing surface run measured 185 nodes per closed ring, 80 stations, 0.075% local chord at the nose and 0.4468–0.4547% local chord on the upper wing within the shock band ([surface evidence](../../agents/engineer/work/008/r2/wingfinal.log)).
- The varying-hinge stabilizer fixture generated a symmetric external mesh with 42,558 tetrahedra and 29,194 prisms. The reread native mesh has 183 nodes per ring, 40 stations on each side and a valid closed fluid domain. This topology test uses one prism layer. Its one-layer count is a bounded regression setting. [Source and command](../../project/engineering/analysis/008/test_generation_path.py) · [Measured output](../../agents/engineer/work/008/r2/gen3.log).
- Mixed-face neighbors now compare normal heights. Equal heights have ratio 1, and a 1.3:1 jump exceeds the 1.2 limit (all dimensionless). The diagnostic sweptjet still fails using the revised definition. Both evidence readers enforce consistent fine-run digests. Impossible side totals and a conflicting history fail the new regressions. [Regression](../../project/engineering/analysis/008/test_quality_regressions.py).


## Resource and progress continuation · 2026-12-25

Removed the converter's estimated/actual generation and audit cell ceilings, worker timeout and RSS supervisor, and forced numerical/Gmsh single-thread settings. Mesh indices use platform-native widths. `--max-cells` remains accepted but ignored with an explicit compatibility message. Full mesh and medium-grid reads have no resource cap; existing refinement and structural checks still apply. The task 006 scripts and historical mesh/audit artifacts are unchanged.

Status goes to stderr, preserving JSON stdout. CAD, domain creation, meshing, native readback and quality phases report elapsed time. Long phases produce heartbeats every 10 s (reporting interval, not a deadline). Prism assembly shows a layer-count progress bar, without claiming an overall ETA. Source: `process_status.py`.

The removed limits were 120 s, 768 MiB worker RSS, and default budgets of 120,000 generated or 1,200,000 audited cells, with fixed 32-bit mesh indices. Source: the pre-continuation converter and reader. Batch sizes, numerical convergence safeguards, geometry size fields, mesh-quality criteria, generated-case physics and output publication rules keep their existing meaning. External libraries and the caller's environment control thread use.

Verification used `agents/engineer/work/008/resource-status/verify.py` and the existing small evidence/transition regression fixtures. All passed: above-cap compatibility mesh read, native indices, direct orchestration, phase/layer output, unchanged generated case text, valid/invalid grid-pair evidence and contradictory-history rejection. No CFD or full sweptjet generation was run. TODO: establish full sweptjet memory/runtime requirements and qualification; operating-system and library representation limits still apply. No qualified mesh is introduced.


## Memory correction · 2026-12-26

The user reported a process kill after 5 h 34 min and a 74.24 GB application reading. Local hw.memsize is 25,769,803,776 bytes (24 GiB). The 22:09 scratch directory contains no serialized candidate. There is no phase or kill transcript for this run, so the exact failing stage and OOM cause remain unconfirmed. Volumetric fine boxes around swept wing surfaces, retained per-layer prism arrays, simultaneous oversized readback tables and duplicate global face sort buffers were concrete sources of excessive memory demand.

The revised converter applies the shock size target on CAD walls, builds prism and reflected-core buffers directly, reads exact-sized tables, chunks coordinate calculations and partitions large native face joins on disk. A separate supervisor samples combined worker and supervisor physical footprint, including native Gmsh allocations. On the observed 24 GiB Mac it stops the worker at 16 GiB, with 8 GiB headroom. Known large buffers have explicit allocation preflights. The monitor reports the peak and phase and exclusively publishes results from scratch. Limits and method details are in the converter README. Machine load, native allocation bursts and the actual production mesh determine feasibility. A full-size successful production conversion remains unverified.

The archived 104,358-cell audit returned every previous report field unchanged. Peak footprints at 0.1 s sampling on this run were 160,121,600 bytes (old) and 121,980,032 bytes (revised, includes supervisor). A small field experiment produced 745 tetrahedra versus 8,257 before the surface restriction. The one-layer native fixture passed topology and symmetry. The forced low-budget CLI published an UNVERIFIED report only. The test_memory_path regression checked native cell ordering, sharded neighbor identity, missing-boundary rejection and allocation preflight. Existing refinement and convergence tests passed. No CFD or full production meshing was run. See project/engineering/analysis/008/memory-evidence.json for sources.

Changed the task 008 CLI, status, mesh schema, native reader/writer, volume generator, shock field, mesh-quality calculations and README. Added memory_budget.py, mesh_schema.py, test_memory_path.py, memory-evidence.json. The task 008 engineering manifest includes these alongside the earlier task changes.
