# Task 008: Revised SU2 mesh requirements and converter

## Request

Let’s update requirements list. Rebuild the script using new specs and requirements:
Cell quality
1. Negative or zero volumes: 0
2. Min orthogonality angle: > 20° (ideally > 25°)
3. Max CV sub-volume ratio: < 200 (ideally < 100)
4. Max CV face area aspect ratio, outside the boundary layer: < 500
5. Skewness (equiskew): < 0.85
6. Max DT / Min DT (history): < 1e6
Boundary layer 7. y+: ≈ 1 (≤ 2) on all walls 8. Prism layers: 30–40 9. Prism growth rate: 1.15–1.2 10. Last prism ÷ first tetrahedron size: 1–2 11. Collapsed prisms: none
Surface resolution 12. Points around each section (upper + lower): 150–250 13. Leading-edge spacing: 0.05–0.1% chord 14. Shock zone spacing (wing upper side, 40–75% chord): 0.2–0.5% chord 15. Trailing edge: blunt, 4–8 cells across 16. Spanwise stations: wing 60–100, stabilizer and fin 30–50 17. Tips: capped, several cells across
Control surfaces 18. Gaps: sealed, or ≥ 5–10 cells across with no sliver cells
Roots and symmetry 19. Half model: flat MARKER_SYM, no skewed cells at the roots 20. Full model: identical left and right meshes
Volume mesh 21. Neighbor size ratio: < 1.2 22. Wake box cell size near the tail: 1–2% of mean wing chord 23. Farfield distance: ≥ 50–100 spans or mean chords
Validation 24. Residual drop: 4–6 orders 25. ΔCL, ΔCD, ΔCMy over the last 500 iterations: < 0.1% 26. Left/right difference in CL and CD: < 0.1%; CSF, CMx, CMz ≈ 0 27. Mesh independence (medium → fine): ΔCL < 1%, ΔCD < 2–3 drag counts

## Goals

- Record the revised 27 mesh and validation criteria as the current task 008 requirements, distinguishing strict thresholds, preferred values, and metrics requiring solved-flow evidence.
- Rebuild the task 006 AVL-to-SU2 converter and automatic qualification for those criteria, using 100 reference mean chords as the far-field interpretation from task 006 clarification.
- Verify without running CFD or high-capacity processes. Do not claim analysis readiness for missing CFD-derived evidence.
- Preserve pre-existing user changes and failed task 006 artifacts, showing diffs before overwriting files.

## Agents

- engineer: owns technical requirements, converter, mesh checks, evidence and project engineering files.
- critic: independent review after engineer manifests are complete.
- certifier: task-specific compliance review after critic PASS.

## Context

- project/project-baseline.md
- project/project-requirements.md
- project/project-state.md
- project/project-data-rules.md
- project/aerodynamic-analysis-methods.md
- project/engineering/analysis/006/
- tasks/006.md
- reviews/006-critic.md
- results/003/GB2A-P-sweptjet/sweptjet.avl

## Pre-existing state

- Baseline commit: `3f4f7a4 Continuous adjoint methodology`.
- Task 006 project and review changes remain uncommitted after critic FAIL, including the diagnostic candidate. They are the starting state for this revised task, not accepted evidence.
- Existing unrelated local changes include `.DS_Store`, `.obsidian/`, `project/engineering/analysis/006/history.csv`, `project/engineering/analysis/006/sweptjet.cfg`, and `project/engineering/analysis/006/2840_backup.csv`. Preserve them.
- Index was empty before dispatch.

## User correction to task 008

Ask engineer to remove all operating limits on the script. Remove mesh limits, time, data and other possible internal hard-coded limits of the script, leave only limits of my machine. Also, add process status print output, and, if possible to estimate, progress bar. Do not change code sense. Call engineer subagnet only.

do not create new task for this correction, act inside task 008

This correction is implemented and reported under task 008. The user restricted this correction to the engineer subagent; no additional critic or certifier call for this correction.

## User memory correction to task 008 · 2026-12-26

Continue in the task 008. I have ran python3 avl_to_su2.py sweptjet.avl -o sweptjet.su2 --case neutral-sea-level.json without limits on my Mac and it has been running from 22:09 to about 03:43. Exited with zsh: killed python3 avl_to_su2.py sweptjet.avl -o sweptjet.su2 --case, highly likely due to Mac out-of-memory. Python been using 74.24 GB of RAM out of 24 existing. 

Task is to optimize how script uses and manages RAM while running. In first, diagnosis the problem and report, is it even possible to optimize memory that way, to make script not use more than 24 GB of internal RAM while processing to avoid OOM. If solution cannot be proposed in python, use other languages with manual memory usage like C++, rust, etc. whatever can be ran on my Mac and will perform the best on this task. If there is no way to realize such a code, stop working and report me why. If it’s real — start working and realize the proper script. Do not call certifier for this task

Engineering owns the diagnosis, memory optimization, bounded verification and evidence. Run critic after engineering work. Do not call certifier because the user explicitly excluded it. Preserve the user's local failed-run files and unrelated changes. Show a proposed diff before overwriting an existing file.
