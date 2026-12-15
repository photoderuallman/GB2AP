# Engineering report · Task 005

## What I did

Created the reproducible Python geometry and loading optimizer, ran the search with the installed AVL 3.52, and replayed the winning shape on a diagnostic refined grid.

## Changes

- `project/engineering/analysis/005/optimize.py` → full portable script.
- `project/engineering/analysis/005/README.md` → operation, model, input provenance, assumptions, limits and results.
- `project/engineering/analysis/005/example/` → matched native input triplet, AVL command stream, full solver log, per-case stability/force and strip results, machine-readable search record.
- `project/engineering/analysis/005/mesh-check.json` → independent mass, force and mesh checks.
- `project/engineering/geometry/005/best.avl` → master copy of the provisional winner's self-contained geometry.
- `project/engineering/log.md` → task entry appended after diff display. Earlier geometries and analyses retain their own assumptions.
- `results/005/engineer.zip` → portable copy of the script, limits, usage and example package. The project-source hyperlinks are available in the full workspace.

## Key numbers

AVL 3.52 completed 192 candidates using seed 5. Of 192 sampled candidates, 77 passed every screen. Trial 179 achieved the highest modeled still-air primary range, **2,848.4 km**. Its modeled takeoff mass is 6,079.5 kg with 2,150.3 kg of fuel (35.4% by mass). Its wing has 33.581 m² of reference area, 14.894 m span and 2.275 m MAC. [Search report and per-phase results](../../project/engineering/analysis/005/example/report.json)

| Case | Mass (kg) | Mach | Lift coefficient | Virtual tail trim (deg) | Static margin (% MAC) | Required thrust (N) |
|---|---:|---:|---:|---:|---:|---:|
| liftoff | 6,079.5 | 0.241 | 0.4311 | 1.64 | 8.3 | 3,038 |
| initial_climb | 5,988.3 | 0.323 | 0.2358 | 2.46 | 8.2 | 6,326 |
| cruise_start | 5,897.1 | 0.830 | 0.1578 | 2.69 | 9.1 | 5,359 |
| cruise_mid | 5,007.3 | 0.830 | 0.1340 | 2.58 | 12.8 | 5,247 |
| cruise_end | 4,251.7 | 0.830 | 0.1138 | 2.48 | 17.2 | 5,168 |
| maneuver | 5,007.3 | 0.830 | 0.1742 | 2.37 | 12.9 | 5,447 |
| approach | 4,251.7 | 0.212 | 0.3905 | -0.10 | 17.5 | 3 |

For the selected candidate, lift reconstructed from printed AVL coefficients differed from each target by at most 1.58 N. A separate diagnostic replay increased the panel count from 592 to 2368 vortices. The largest relative change in Trefftz induced drag across the cases was 2.63%. The three deliverable inputs retain the user-specified discretization. The approach requires only 3.4 N under the template grid and 6.0 N on the finer grid. Installed idle thrust, a different descent path or gear drag could change that case's pass/fail result. [Mesh and force checks](../../project/engineering/analysis/005/mesh-check.json) · [AVL input geometry](../../project/engineering/analysis/005/example/best.avl) · [Loaded masses](../../project/engineering/analysis/005/example/best.mass) · [Native run cases](../../project/engineering/analysis/005/example/best.run)

## Assumptions

The user authorized labeled provisional assumptions. Fuel, dry weights, clearance, packaging, phase speeds, thrust, TSFC, noninduced drag, strip loading and static stability screens are documented in the [model description](../../project/engineering/analysis/005/README.md). Rated low-altitude thrust and the cruise flow proxy use the SJ30 analogue from task 002. Installed values and whole-aircraft polars remain open.

## Open doubts

TODO: establish physical cabin and baggage fit, tank installation, engine and component mass properties, thrust and drag maps, airfoil polars and transonic performance; specify runway, stall, maneuver, gust, engine-failure, icing, control and reserve requirements. A passing discrete flight screen establishes feasibility only within the stated proxy model and search. Operational performance, global optimality and compliance remain unassessed.
