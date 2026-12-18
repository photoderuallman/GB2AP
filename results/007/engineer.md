# Task 007 engineering record

## What I did

Read Palacios, Economon, Wendorff and Alonso, *Large-scale aircraft design using SU2* (AIAA 2015-1946), especially Sections II.D–E. Implemented the flow-restart → continuous adjoint → gradient projection → bounded update → mesh deformation sequence with optional objective verification and iteration on newly evaluated states. Checked the flow loading, projection file format and deformation diagnostics against the installed SU2 8.6.0 source and executed the binaries on the bundled QuickStart case.

## Changes (path → what)

- `project/engineering/analysis/007/optimize_mesh.py` → Python CLI, solver orchestration, bounded design update, error handling and publication.
- `project/engineering/analysis/007/wing_incidence.cfg` → illustrative aircraft design variable derived from the task 003 root geometry and task 006 mesh markers.
- `project/engineering/analysis/007/README.md` → input contract, CLI example, solver costs, limits and verification scope.
- `project/engineering/log.md` → task entry presented as a diff before append.

## Key numbers (unit + source)

Real executable test on the installed SU2 8.6.0 QuickStart NACA 0012 Euler case. Ran a separate direct baseline in scratch first. Added `HISTORY_OUTPUT= (ITER, RMS_RES, AERO_COEFF)` to the supplied CFG to record the coefficient for verification. The supplied case sets Mach 0.8 (dimensionless), angle of attack 1.25° and a log10 RMS density criterion of −8. Source: `/Users/photoderu/SU2-src/QuickStart/inv_NACA0012.cfg`. Its baseline converged at log10 RMS density −8.011200637, reported in scratch `baseline/history.csv`. The test design variable rotates the complete airfoil about its quarter-chord point. The numerical test inputs were chosen for software verification: rotation bound 0.02°, adjoint cap 2000 iterations, adjoint log10 RMS density threshold −5.

From `agents/engineer/work/007/baseline`, the external run was `OMP_NUM_THREADS=1 /Users/photoderu/SU2/bin/SU2_CFD verify.cfg` (exit 0). From `agents/engineer/work/007`, the equivalent reproducible optimizer command against that external pack is:

```sh
OMP_NUM_THREADS=1 python3 ../../../../project/engineering/analysis/007/optimize_mesh.py \
  --config baseline/verify.cfg --mesh baseline/mesh_NACA0012_inv.su2 \
  --history baseline/history.csv --restart baseline/restart_flow.dat \
  --design rotate.cfg --step .02 --adj-residual -5 --adj-iter 2000 \
  --su2-bin /Users/photoderu/SU2/bin --output new-candidate.su2
```

The test overlay `rotate.cfg` contains `DV_KIND= ROTATION`, `DV_MARKER= (airfoil)` and `DV_PARAM= (0.25, 0, 0, 0.25, 0, 1)`, defining the out-of-plane axis in the unit-chord test coordinate system. Run the same command with `--cycles 2` and a fresh output name for the verified test. Each run exited 0 with one changed mesh as its sole published file. Source: scratch `final0.log`, `final1.log`, `end0/` and `end1/`. The logs recorded these dimensionless drag coefficients: baseline 0.02148054596, first verified shape 0.02112128049, second verified shape 0.02074246789. A lower-surface Hicks–Henne step at dimensionless chord fraction 0.25 with amplitude 0.0001 in the unit-chord coordinate system yielded 0.02148151165 and the script rejected it with exit 1 and no published mesh. Source: scratch `verified.log`. The task 006 input check also returned exit 1 before launching any solver because its final history residual exceeded the default threshold.

SHA-256 identifiers for the successful QuickStart runs:

| Input or output | SHA-256 |
|---|---|
| Baseline CFG | `9eeb87474f8b424e45bee9a98abd9ceffba60e5e70d9dfca598ff3438058ea2b` |
| Baseline mesh | `9094b51c2628d3bb4c865d774b2308dbb59a213ad19c007cfcd7d57e7aaeebeb` |
| Baseline flow restart | `3fc6ff0b1e6491963055536dcb60a765938948addd7cadd9346cab0bef7e5ee0` |
| Baseline history CSV | `3d69c4d0a68c527195c570d7937fa35b1e46d365635ce2b34c2e854dfb4187c9` |
| Candidate mesh | `29b33658031d37766eaf17d1e331069a4cb8ab21c8b08fb53ea7ce7714e4f916` |
| Mesh after two accepted updates | `b4cabeae85fa17461810ed6b8ce768314df9bfd784f50aca27d341b7d58d452d` |

## Assumptions

A user-supplied converged flow, matching history and unchanged operating condition are essential. Full coordinate matching detects many restart mistakes but cannot identify unrelated configurations on an identical mesh. The default CLI minimizes drag without enforcing fixed lift, trim or a geometric envelope. SU2's default continuous RANS treatment freezes viscosity. Use a solver/build and design parameterization compatible with the user's physical case. Stage progress is shown as completed stages over the selected cycle budget.

## Open doubts

TODO: supply a converged project flow pack and review the aircraft design variables, allowable increments, aerodynamic constraints, mesh quality and evaluation accuracy. The supplied project history is unconverged by the default density screen. No three-dimensional aircraft optimization, flight-performance improvement or approved geometry is asserted. Numerical agreement of the continuous gradient with the discrete objective is case dependent, as seen in the rejected airfoil trial. The controls in this CLI support single-objective bounded updates rather than SLSQP with general constraints.

## Direct-only configuration check after critic review

Removed every adjoint-specific option from the QuickStart baseline configuration, including its JST convection scheme and CFL reduction factor. The resulting direct-only configuration SHA-256 is `d64e4be24a1db030f240a7654971d4a20e7bef6a0fb9fd03037dd8f3592d847e`. Repeated the candidate-only command above with `--config round2/direct.cfg`. The updated driver selected JST, capped the initial adjoint CFL at the QuickStart value, converged, projected the gradient and published the mesh (exit 0). The output was byte-identical to the candidate from the explicit adjoint configuration. Source: scratch `round2/fallback.log` and SHA-256 comparison.
