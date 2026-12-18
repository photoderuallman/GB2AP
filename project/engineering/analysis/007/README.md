# Optimize an SU2 mesh from an existing flow solution

[optimize_mesh.py](optimize_mesh.py) takes one bounded design step by default. It runs SU2_CFD in continuous adjoint mode against the supplied flow restart, projects the surface sensitivity with SU2_DOT, then moves the surface and volume with SU2_DEF. The only published file is the changed native `.su2` mesh. Progress and diagnostics go to the terminal. The candidate improves the linearized objective. Its actual drag, lift or moment must be evaluated on the changed geometry.

## Run on an aircraft CFD pack

From the repository root, point `case_dir` at a **converged** steady direct analysis with the task 006 marker names. The following example permits a wing incidence increment of up to 0.02° per step, an illustrative user-set bound. The [example design](wing_incidence.cfg) moves the complete wing shell about a spanwise line through the wing root leading edge from [the source geometry](../003/sweptjet.avl). Its objective is total drag over the original configuration's monitoring markers. This free-incidence example imposes no lift or trim target.

```sh
optimizer=project/engineering/analysis/007
case_dir=/path/to/converged/CFD-pack
python3 "$optimizer/optimize_mesh.py" \
  --su2-bin /Users/photoderu/SU2/bin \
  --config "$case_dir/sweptjet.cfg" --mesh "$case_dir/sweptjet.su2" \
  --restart "$case_dir/restart.dat" --history "$case_dir/history.csv" \
  --design "$optimizer/wing_incidence.cfg" --objective DRAG --step 0.02 \
  --output wing-candidate.su2
```

Use a new output filename in an existing directory. SU2 runs in a private temporary directory on the output filesystem, which Python cleans up on success or handled failure. Publication uses a hard link with exclusive creation. Use a local filesystem that supports hard links. The script uses Python 3.9 or later and standard-library modules. Specify the SU2 binary directory or use `SU2_RUN` or `PATH`. Tested with SU2 8.6.0 Harrier.

| Input | What to provide |
|---|---|
| `--config` | Original SU2 physical and numerical settings including `MARKER_MONITORING` and fixed reference scales. Use a standalone steady, single-zone, fixed-angle, stationary compressible Euler, Navier–Stokes or RANS case supported by the installed continuous adjoint. Keep the flow model, boundary conditions, reference quantities and solver revision consistent. Auxiliary data files and multiline configuration entries are outside this interface. |
| `--mesh` | Original, unpartitioned ASCII SU2 volume mesh with the same coordinate system, ordering, boundary markers and connectivity as the flow run. The script compares the coordinates of every mesh point with the binary restart. |
| `--restart` | Native binary direct-flow restart (usually `restart.dat`) containing coordinates and conservative variables, including turbulence fields where applicable. A visualization or force summary cannot supply the interior flow state. |
| `--history` | SU2 CSV history for that restart, including `rms[Rho]`. Use a matching final write from the same case. For checked iterations also include the objective coefficient (`CD`, `CL` or `CMy`) via `HISTORY_OUTPUT= (ITER, RMS_RES, AERO_COEFF)`. The density threshold screens convergence. Review the other equations, force history and the match between config and outputs before use. |
| `--design`, `--step` | Set SU2's native `DV_KIND`, `DV_MARKER`, `DV_PARAM` and any necessary FFD/deformation options in an overlay or in the main config. All scalar variables share the listed moving markers. Supply a positive maximum increment for each scalar DV in native units. Supported kinds are listed in the script. FFD variables need a mesh prepared with complete SU2 FFD box, control-point and surface-point data. Reuse an FFD-annotated copy of the baseline mesh only if it preserves the baseline geometry and ordering. |
| Objective | Default minimizes `DRAG`. Select `LIFT` or `MOMENT_Y` as needed and add `--maximize` to reverse direction. Supply explicit positive reference scales for comparable coefficients. This driver uses the native DVs and CLI objective. SU2 Python options such as `OPT_CONSTRAINT`, `OPT_OBJECTIVE` and `DEFINITION_DV` do not define its optimization problem. |

## Repeat or verify

For a direct-only case, the adjoint defaults to the Jameson–Schmidt–Turkel (`JST`) convection scheme. If an explicit direct `CFL_NUMBER` is supplied without an adjoint reduction factor, the driver starts from SU2 8.6.0's default dimensionless factor of 0.8 and caps the initial adjoint CFL at 10 (dimensionless), the installed QuickStart value. Explicit `CONV_NUM_METHOD_ADJFLOW` and `CFL_REDUCTION_ADJFLOW` settings take precedence. Sources: installed `Common/src/CConfig.cpp` and `QuickStart/inv_NACA0012.cfg`.

With the default mode, run direct CFD **externally** on the output geometry, then pass that mesh and its matching new flow pack into the next invocation. Never reuse the old flow as the converged solution of a changed shape. If external reevaluation is inconvenient, add `--cycles N` for up to N adjoint updates with a warm-started direct check for each new geometry. Use a fixed flight condition and verify the force convergence accuracy is adequate to resolve the improvement. The driver accepts strictly improved computed coefficients, recomputes the next gradient at the accepted state and stops on a nonimproving trial. If the first trial fails, it publishes no mesh. A later rejected trial returns the most recently accepted mesh. Step bounds apply per update and do not limit cumulative motion.

The normalized gradient step minimizes the linearized signed objective inside an ellipsoid with the supplied per-variable radii. SU2_DOT uses a geometry probe of 0.001 native DV units per scalar variable, the default in the installed SU2 Python projection helper. This geometry probe requires no additional flow solves. The script defaults to a 3000-iteration adjoint budget and a log10 RMS density residual limit of −8 for both primal and adjoint, engineering choices in [the CLI](optimize_mesh.py). Override these numerical controls for your case with `--adj-iter`, `--flow-residual` and `--adj-residual`. The latter two refer to SU2's reported log10 residuals, not fractional changes. Reaching a budget without meeting the adjoint threshold aborts. SU2's native continuous adjoint includes its own direct-flow bookkeeping iteration. The default driver never launches a separate direct analysis.

Palacios et al. use a continuous adjoint, project surface sensitivities onto shape variables, and repeatedly change the mesh while evaluating objectives and constraints (Sections II.D–E). Their aircraft studies use SLSQP, including lift, trim and thickness constraints. This script implements the simpler, bounded single-objective update above. A finite cycle count or a completed adjoint solve does not establish optimality or aircraft-level feasibility. The minimum-cell-measure and coordinate checks do not establish boundary-layer resolution or positive Jacobians throughout all hybrid cells. Inspect the deformed aircraft mesh and its force behavior before adopting it. [Supplied paper](../../../../agents/engineer/knowledge/cont-adj-met.pdf) · [SU2 source for the installed version](https://github.com/su2code/SU2/tree/v8.6.0)

## Verification and project status

The independent Euler smoke test uses SU2's bundled NACA 0012 QuickStart mesh. With the externally converged flow it exercised the candidate-only path and two warm-started design cycles through the actual executables. The latter reduced the computed dimensionless drag coefficient from 0.02148055 to 0.02112128 and then 0.02074247 for a user-selected 0.02° airfoil rotation bound. A different Hicks–Henne step increased computed drag and was rejected before publication. These are software checks on an airfoil. See the [verification record](../../../../results/007/engineer.md).

The checked-in task 006 case is a lifting-surfaces-only model. Its local CFD history at task intake ends with log10 density RMS residual −0.1044366801, above the driver's default −8 limit. TODO: supply a converged, matching task 006 flow pack at the intended condition and select a design space and constraints for the intended aircraft study. No task 006 geometry was optimized. [Task 006 CFD history](../006/history.csv) · [Geometry scope](../006/README.md)
