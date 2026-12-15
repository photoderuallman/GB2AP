# GB2A-P swept twin jet · 45% fuel case

Task 004 represents the second row of task 002's *Swept jet near the mass ceiling* table. At **8,500 kg takeoff mass**, the trial carries **3,825 kg usable fuel**. The central mission model gives **3,580 km primary ground range into a constant 50 kt headwind**, or **4,000 km in still air**, rounded as in that table. The AVL cases show how the lifting surfaces carry the aircraft at the corresponding masses. [Task 002 study, project copy](../002/study.md#swept-jet-near-the-mass-ceiling)

## Open or run the package

Extract the ZIP and open a terminal in the folder containing `sweptjet45.avl`. Install AVL or use the existing installation. On the project Mac, the batch executable is `/Users/photoderu/AVL/bin/avl`.

For an interactive session, start `avl sweptjet45`. Enter `OPER`, select a case by number, and enter `X` to solve it. Enter `G` in the OPER menu to view the wing, horizontal stabilizer and fin. Plotting needs a working graphics display. The geometry embeds all airfoil coordinates.

For batch analysis, run these shell commands from the package folder. They create a fresh output directory for each run.

```sh
out=$(mktemp -d)
cp sweptjet45.avl sweptjet45.mass sweptjet45.run check.in "$out/"
(cd "$out" && avl < check.in > solver.log)
printf '%s\n' "$out"
```

The command file loads the geometry, takeoff mass breakdown and saved cases. Read `full.ft`, `start.ft` and `end.ft` for total forces and the corresponding `.fs` files for spanwise loads. Use the individual saved mass in each case. Applying AVL's global `MSET` to every case would replace the cruise masses with the takeoff mass. [Batch commands](check.in) · [Native run cases](sweptjet45.run)

## Lifting surfaces and mass

The task 002 trade varied fuel fraction at a fixed gross mass and prescribed efficiency. This package uses the same S32 geometry for a direct loading comparison. It has a tapered wing with 32° quarter-chord sweep, raised tips and a NASA SC(2)-0612 section. The conventional horizontal tail uses NACA 2412 and the fin uses NACA 0010. Geometry coordinates use metres with x aft, y right and z up. The full span is 22.4867 m, reference wing area 34.2465 m² and mean aerodynamic chord 1.65571 m. The wing bridges the fuselage centerline for the circulation calculation. The twin engines, nacelles, pylons and fuselage are outside the aerodynamic model. Only the title differs from the original S32 geometry master. [Packaged geometry](sweptjet45.avl) · [S32 master, project copy](../../geometry/003/sweptjet.avl)

| Takeoff item | Mass |
|---|---:|
| Equipped aircraft allowance, excluding occupants and bags | 4,449 kg |
| Two occupants | 180 kg |
| Baggage | 46 kg |
| Usable fuel | 3,825 kg |
| **Total** | **8,500 kg** |

The takeoff masses come from task 002. They close the budget at 45% usable fuel. At the study density of 800 kg/m³, this load needs 4.78 m³ usable fuel volume. The outboard wing panels enclose only about 4.00 m³ gross before structural and systems deductions. TODO: establish usable wing and center tank volumes, equipped mass breakdown and baggage installation. [Mass file](sweptjet45.mass) · [Task 002 airframe and fuel study, project copy](../002/study.md#airframe-fuel-and-structure)

## Mission assumptions and case masses

Task 002 assigns 3% of takeoff mass (255 kg) to takeoff, climb, descent and approach, with no route distance credited. For its reduced model, that entire allowance is deducted before the primary leg. The central SJ30 analogue gives cruise coefficient K = 8,534.13 km from the published 475 kt true airspeed and 1,188 lb/h total fuel flow at an assumed reference mass of (13,950 − 4,850/2) lb. The reference mass is the study's half-fuel assumption. The screening model makes fuel flow proportional to aircraft mass. It retains a 185.2 km alternate and 0.75 h of cruise-equivalent holding at destination. [Task 002 calculation, project copy](../002/screen.py) · [SJ30 analogue data](https://www.aopa.org/news-and-media/all-news/2023/june/pilot/turbine-the-only-flying-sj30-syberjet)

The zero-usable-fuel mass is 4,675 kg. At 879.7 km/h TAS, the mass needed at primary-leg end is 4,675 kg × exp[(185.2 km + 879.7 km/h × 0.75 h) / K] = **5,161.57 kg**, including **486.57 kg usable fuel**. The primary leg begins at 8,245 kg, giving air distance K × ln(8,245 / 5,161.57) = 3,997.10 km. At 475 kt TAS with a 50 kt headwind the ground distance is 3,997.10 km × (475 − 50)/475 = **3,576.35 km**, the **3,580 km** table entry. The wind applies only to the primary leg. The two cruise cases use true airspeed. [Task 002 method, project copy](../002/study.md#calculation-method-and-limits)

## AVL cases and verification

| Case | Mass / usable fuel (kg) | Mach | TAS (m/s) | Solved CL | Angle of attack | Elevator |
|---|---:|---:|---:|---:|---:|---:|
| 1 · full-fuel, clean static reference | 8,500 / 3,825 | 0.3000 | 102.088 | 0.38130 | +0.825° | −5.058° |
| 2 · primary leg start, cruise equivalent | 8,245 / 3,570 | 0.8281 | 244.361 | 0.21730 | −1.703° | −2.948° |
| 3 · primary leg end, reserves aboard | 5,161.57 / 486.57 | 0.8281 | 244.361 | 0.13603 | −2.455° | −1.977° |

Case 1 uses the task 003 sea-level static check with density 1.225 kg/m³. Cases 2 and 3 use the task 002 analogue speed at task 003's assumed 11 km standard geopotential altitude, with density 0.36392 kg/m³ and speed of sound 295.07 m/s. All cases impose level 1 g lift (g = 9.80665 m/s²) and trim the elevator to zero pitching moment. All mass items share the wing's analytical quarter-chord datum at (5.29736, 0, 0) m. The inertia fields are zero placeholders for steady calculations. TODO: establish component stations, fuel-burn CG travel and inertias for physical trim, stability and dynamic analysis. [Run cases](sweptjet45.run) · [Task 003 atmosphere and datum, project copy](../003/README.md)

On 14 December 2026 AVL 3.52 loaded the three native inputs and solved all cases in a fresh directory, exiting with status 0. The grid contains 1,512 vortices across the mirrored wing, mirrored horizontal tail and fin. For each case, lift computed from the printed CL, density, TAS and area balances case weight within 1.4 N. AVL reports zero pitching moment to its five printed decimal places. CL, pitching-moment coefficient and Mach are dimensionless. The earlier S32 grid refinement changed induced drag by about 2.5–2.7% in the task 003 trials. [Solver log](evidence/solver.log) · [Case 1 forces](evidence/full.ft) · [Case 2 forces](evidence/start.ft) · [Case 3 forces](evidence/end.ft) · [Input checksums](evidence/SHA256SUMS)

AVL's linear compressibility correction gives a diagnostic lift distribution and pitch balance at these cruise points. Profile drag is set to zero. Wave drag, skin friction, separation, installed thrust and fuel flow must be established independently to substantiate the ground-range estimate. TODO: validate the whole-aircraft drag polar and installed propulsion performance, then integrate the mission with a defined reserve policy. [Project methods, project copy](../../../aerodynamic-analysis-methods.md)
