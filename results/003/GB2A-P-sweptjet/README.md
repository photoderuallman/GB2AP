# GB2A-P swept jet · AVL package

Analyze the lifting surfaces of task 002's optimistic twin-turbofan trial using AVL 3.52. The primary condition is the full-fuel, 8,500 kg loading case. The **7,090 km** figure came from a mission sensitivity with a 55% usable fuel fraction and an optimistic analogue efficiency. It has no aerodynamic validation. This package tests lift and pitch balance at an assumed center of gravity (CG). [Task 002 study](../002/study.md)

## Run

Start in the directory containing this README. All airfoil coordinates are embedded in `sweptjet.avl`. The geometry, mass file and run file use the same basename. The shell commands below create a fresh output directory so AVL can write without prompting to replace old force files.

```sh
run_dir=$(mktemp -d)
cp sweptjet.avl sweptjet.mass sweptjet.run check.in "$run_dir/"
(cd "$run_dir" && avl < check.in > solver.log)
printf '%s\n' "$run_dir"
```

On the project Mac, use `/Users/photoderu/AVL/bin/avl` in place of `avl` for direct batch operation. Open `case1.ft`, `case2.ft` and `case3.ft` in the printed directory for total forces. Files `case1.fs` and `case3.fs` contain spanwise strip forces at the reference and upper-Mach conditions. The [command file](check.in) executes LOAD, MASS and CASE, then selects and solves each case in OPER. For interactive use, run `avl sweptjet`, enter `OPER`, select a case by number, enter `X`, then use `FT` or `FS`. [AVL User Primer](https://web.mit.edu/drela/Public/web/avl/AVL_User_Primer.pdf)

## Geometry and loading

The planform uses the reference AVL wing's span stations, chords, vertical coordinates, zero twist and rising tip. Each outboard section moves aft to give 32° quarter-chord sweep, the engineering test angle defined in task 002. To model continuous circulation through the center, the root chord extends horizontally inboard from each 0.75 m station to the symmetry plane with the same sweep. This numerical bridge adds 3.30 m² to the 30.95 m² exposed projected area. It supplies no evidence of center tank volume. The original horizontal tail and fin sections, translations, incidences and hinge fractions carry over. AVL follows the local hinge line for each control. The rudder has uniform gain along its hinge. The wing uses NASA SC(2)-0612, the horizontal tail NACA 2412 and the fin NACA 0010. AVL uses their mean camber lines. The fuselage, nacelles, inlet, pylons, tanks and jet forces have no aerodynamic representation here. [Reference model](../../data/gb2a/gb2a.avl) · [Task 002 section ordinates](../002/sc20612.csv) · [NASA TP-2969, Table XVII](https://ntrs.nasa.gov/api/citations/19900007394/downloads/19900007394.pdf#page=34)

Geometry inputs use metres and the original AVL origin with x aft, y right and z up. The full projected span is 22.486659 m. Trapezoidal integration over both semispans gives Sref = 34.246526 m² and a mean aerodynamic chord of 1.655706 m from ∫c² dy / Sref. The moment datum is x = 5.297356 m, y = z = 0 m, where x is the chord-weighted mean quarter-chord position ∫x¼c dy / Sref, using the full modeled span. These geometry-derived references replace the earlier file's header values for this candidate. The solver's force reports label their own body-axis convention. [Geometry](sweptjet.avl)

The [mass file](sweptjet.mass) assigns 3,599 kg to equipped mass, 180 kg to two occupants, 46 kg to bags and 4,675 kg to usable fuel. Those task 002 budget items sum to 8,500 kg. The fuel budget implies 5.84 m³ usable fuel at 800 kg/m³, against about 4.00 m³ gross in the supercritical outer panels. Task 002's proposed clear baggage bay occupies 0.38 m³ within the user's 2 m³ limit. Tank and baggage installation remain open. The mass file colocates the budget items at the analytical moment datum. Zero inertia entries denote omitted data for this steady calculation. TODO: establish physical item stations, tank geometry, actual CG over fuel burn and mass moments before dynamic-mode or flight-trim analysis. [Task 002 study](../002/study.md)

## Run cases and checks

All cases impose full gross mass at 1 g for comparison. Case 1 is an analyst-selected moderate-Mach check in sea-level standard atmosphere. Cases 2 and 3 use the bounds of the project's cruise target at an assumed 11 km geopotential altitude. The air densities are 1.225 kg/m³ at sea level and 0.36392 kg/m³ at altitude. Speeds follow a = 340.294 m/s and 295.07 m/s respectively. These are isolated loading conditions. A mission trajectory would burn fuel before reaching altitude. [Standard atmosphere](https://www.pdas.com/atmos.html) · [Project baseline](../../../project-baseline.md) · [Saved cases](sweptjet.run)

| Case | Mach | TAS (m/s) | Target lift coefficient | Solved angle of attack | Elevator | Trefftz induced drag coefficient |
|---|---:|---:|---:|---:|---:|---:|
| 1 · static check | 0.30 | 102.088 | 0.381299 | +0.825° | −5.058° | 0.0043363 |
| 2 · high-speed sensitivity | 0.80 | 236.056 | 0.240058 | −1.441° | −3.146° | 0.0038062 |
| 3 · high-speed sensitivity | 0.83 | 244.908 | 0.223018 | −1.653° | −3.023° | 0.0038961 |

The [solver transcript](evidence/solver.log) records AVL 3.52 reading the package and executing the three cases on 13 December 2026. Exit status was 0. The coefficient targets follow CL = mg / (½ρV²Sref) with g = 9.80665 m/s². Using printed CLtot, speed and density reproduces the 83,357 N full-gross weight to within 1 N in each case. The elevator solves zero pitching moment about the assumed datum. Flap, aileron, rudder, sideslip and angular rates stay at zero. Coefficients and Mach numbers are dimensionless. [Case 1 forces](evidence/case1.ft) · [Case 2 forces](evidence/case2.ft) · [Case 3 forces](evidence/case3.ft)

The supplied grid has 1,512 vortex elements. A coarser 736-element check yielded Trefftz induced drag coefficients of 0.0042238, 0.0037095 and 0.0038018 in case order. Refinement changed these by +2.66%, +2.61% and +2.48% respectively. The largest elevator change was 0.22°. Coarse / supplied discretizations respectively use 12 / 16 wing chordwise panels, 3,12,5,2 / 4,18,8,3 spanwise panels on successive wing intervals, 8 / 12 tail chordwise panels, 8 / 12 horizontal-tail spanwise panels and 10 / 14 fin spanwise panels. All panels use AVL cosine spacing. The pair measures grid sensitivity only. [Fine-grid totals](evidence/case1.ft)

Use the moderate-Mach result for preliminary lift distribution and pitch-trim studies. At Mach 0.80–0.83 the swept wing's normal Mach is approximately 0.68–0.70, while the less swept tails experience a higher normal Mach. AVL applies a linear Prandtl–Glauert correction. Its high-Mach outputs provide diagnostic trends. Wave drag, skin friction, separation, installed drag, buffet, flight stability margins and range require separate evidence. Here zero profile drag causes the reported CDtot to contain only induced drag. TODO: establish full-aircraft aerodynamics and installed thrust before using these results for a range or operating-limit decision. [Project methods](../../../aerodynamic-analysis-methods.md) · [AVL User Primer](https://web.mit.edu/drela/Public/web/avl/AVL_User_Primer.pdf)

The revision identifier is task 003, S32. The export is byte-identical to the [standalone master](../../geometry/003/sweptjet.avl). The task 002 mission calculations remain the source of the range case. Existing reference-wing solver or mass results apply only to their original configuration. [Input SHA-256 checksums](evidence/SHA256SUMS)
