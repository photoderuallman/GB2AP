# Task 008 mesh requirements and AVL-to-SU2 converter

The 008 converter supersedes task 006 for new exports. Its qualification gate measures the serialized file and rejects any failed, missing or incomplete mandatory check. Exit 0 means PASS. Exit 2 means FAIL or UNVERIFIED. The task 006 files retain their original definitions. The user supplied the numerical requirements in [task 008](../../../../tasks/008.md). This tool models full lifting-surface configurations with neutral, sealed control surfaces.

| ID | Measured requirement and interpretation |
|---|---|
| 1 | No nonpositive tetrahedron volumes or prism Jacobians. |
| 2 | Minimum SU2 dual orthogonality strictly above 20°. Preferred above 25°. |
| 3 | Maximum dual sub-volume ratio strictly below 200. Preferred below 100. |
| 4 | Maximum dual-face area ratio strictly below 500 among tetrahedron vertices outside the prism stack. Mixed interface vertices belong to the layer. |
| 5 | Maximum normalized angular skewness strictly below 0.85. The metric includes element face and dihedral angles and uses regular tetrahedron and right equilateral prism reference angles. |
| 6 | Maximum of the per-iteration Max DT / Min DT ratios strictly below 1,000,000. |
| 7 | First off-wall y+ at every wall sample ≤2, target approximately 1. |
| 8–11 | Each column has 30–40 prisms. Every measured successive normal-height ratio is 1.15–1.2 inclusive. Every last-prism normal height / adjacent tetrahedral altitude is 1–2 inclusive. Zero collapsed wedges. |
| 12–14 | Each mesh section ring has 150–250 upper and lower skin nodes combined. LE-incident facets span 0.0005–0.001 local chord. Upper-wing facets intersecting 0.40–0.75 local chord span 0.002–0.005 local chord. Sweep is removed using source station frames. |
| 15–17 | Blunt TE crossing of 4–8 triangular cells on each strip. Each wing side has 60–100 span stations, and each stabilizer or fin side has 30–50 stations. An exposed tip must close and have at least three facets across mid-chord (operational meaning of “several”). |
| 18 | Sealed neutral hinges with adjoining moving and fixed skin edges. Open gaps require at least 5–10 cells with no slivers and are outside the converter's supported geometry. |
| 19–20 | The converter publishes full domains. Half-domain MARKER_SYM is inapplicable to generated meshes. Suitable symmetric input uses a temporary plane cut and reflected tetrahedra to construct the full model. Reflected nodes and volume-cell vertex sets must match. |
| 21–23 | Every face-neighbor length ratio (same-type cubic-root-volume ratio; mixed prism/tetrahedron normal heights, larger divided by smaller at each common vertex) is strictly below 1.2. Tetrahedral maximum edge lengths in the wake box are 0.01–0.02 reference chord. Default box covers the tail TE envelope extended 1 reference chord downstream and 0.01 chord laterally and vertically (sampling policy). Override with --wake-box XMIN YMIN ZMIN XMAX YMAX ZMAX in metres. Minimum far-field clearance ≥100 AVL reference chords, the selected upper end of the user range. |
| 24–26 | Every SST conserved-variable log10 RMS residual drops at least four orders, preferably six. CL, CD and CMy peak-to-peak changes over 500 consecutive iterations are each strictly below 0.1% of the final absolute coefficient. Side CL and CD differ by strictly less than 0.1% of their mean magnitude. Set --symmetry-zero-tolerance to the approved absolute limit for CSF, CMx and CMz. Missing limits or undefined denominators leave the comparison unverified. |
| 27 | Medium-to-fine absolute CL difference below 1% of fine CL. Strict absolute CD change below 2 drag counts by default. A recorded drag_count_limit in [2,3] selects a limit in the stated user range. One drag count equals 0.0001 CD. |

## Run

From the repository root with the documented task 006 Python/Gmsh environment:

```sh
export PYTHONPATH=/opt/homebrew/lib
py=/Users/photoderu/venvs/headroom/bin/python
dir=project/engineering/analysis/008
old=project/engineering/analysis/006
avl=results/003/GB2A-P-sweptjet/sweptjet.avl
"$py" "$dir/avl_to_su2.py" "$avl" -o /tmp/task008-new/sweptjet.su2 --case "$old/neutral-sea-level.json"
"$py" "$dir/avl_to_su2.py" --validate-only "$old/sweptjet-diagnostic.candidate.su2" --source-avl "$avl" --case "$old/neutral-sea-level.json"
```

A mixed prism/tetrahedron transition uses the distance normal to the shared triangular face. Both equal heights give a neighbor ratio of 1. The mixed pair must satisfy the directional transition and the stricter neighbor limit. The bounded regression checks both an equal-height pair and an excessive jump.

The same command line supports --keep-candidate, --evidence and --wake-box. Use --help for the other controls. Generation requests 35 layers, growth 1.18, curved leading-edge segments, spanwise and chordwise distributions, blunt TE strips and a refined wake. Actual measurements determine all verdicts.

## Running on a 24 GiB Mac

Use the same conversion command with a fresh output basename. From this directory, for example:

```sh
python3 avl_to_su2.py sweptjet.avl -o rerun/sweptjet.su2 --case neutral-sea-level.json --keep-candidate 2>mesh-run.log
```

The supervisor reads physical memory from macOS and reserves one third for system headroom. On a 24 GiB machine it stops the numerical worker when the combined sampled Darwin physical footprint reaches **16 GiB**. It also checks the critical macOS system pressure flag. On Linux it uses RSS plus swap and the smaller of physical RAM and the cgroup v2 root memory.max when available. `--memory-gib` can set a lower budget. For example, `--memory-gib 12` leaves more headroom for other applications. There is no runtime deadline or cell ceiling. `--max-cells` is a deprecated, ignored argument.

Gmsh and numerical libraries run single-threaded in the worker to limit concurrent native allocations. The shock size field applies on the named CAD surfaces. Large face matching operations partition records in a temporary directory on the output filesystem, requiring free disk space. The reader counts tetrahedra and prisms first, uses the smallest supported signed index width that fits, then reads the entire mesh. Prism extrusion writes directly into the final arrays. These changes keep the same criteria and visit every cell.

The budget is a **sampled stop threshold**, not an OS-enforced allocation quota. Native allocations can grow between 0.1-second samples. Known large readback, reflection and extrusion buffers are checked before allocation. The numerical worker writes only inside scratch. The supervisor publishes completed files after normal exit, and on a memory stop writes an UNVERIFIED report with the reason, last phase, peak phase, sampled peak and budget in bytes. During a read-only audit without an output basename the report goes to stdout. Exit 2 means the mesh was rejected or remains unverified. If macOS kills the supervisor too, a report cannot be guaranteed. A full-size run completing within 24 GiB has not been demonstrated. See the [bounded measurements](memory-evidence.json).

Phase messages and elapsed-time updates go to stderr, leaving stdout as JSON. Long phases report elapsed time every 10 s (a reporting interval, not a deadline). Prism insertion displays a bar for the actual number of layers assembled. CAD, Gmsh meshing and quality analysis have no reliable time estimate, so they show phase status rather than a speculative overall percentage. This does not execute CFD.

The [generation report](generation.mesh.json) is historical task 008 evidence of the removed preflight policy. Its estimate of 1,069,075 prisms before junction clipping excludes core tetrahedra and is no longer a generation ceiling. No new full sweptjet generation was run for this continuation. The [existing diagnostic audit](sweptjet-diagnostic.audit.json) retains its original failed result.

## External evidence

Use the task 006 [digest-bound evidence bundle and grid-pair record](../006/README.md), with 008's geometry and case digests. For checks 6 and 24–26 add a fine_run object with config and history entries, each containing a relative path and sha256. The actual solver configuration is compared against the reference case. If a grid-pair record is present its fine configuration and history digests must match fine_run. Side integrals must sum to the total force coefficient, and must agree with complete mirrored marker sums where available. The fine history requires consecutive Inner_Iter and the columns Min DT, Max DT, all seven SST rms[...] fields, CL, CD, CMy, CSF, CMx, CMz and per-marker CL/CD. Where unpartitioned surfaces exist, include consistently normalized whole-side integrated CL_left, CL_right, CD_left and CD_right. The provenance producer is responsible for those integrals. Each grid-pair history also needs 500 consecutive converged samples with CL, CD, CMy and rms[Rho]. A separate wall_y_plus export must cover every wall marker/node pair. These checks only read supplied artifacts. No flow iterations run.

Only native tetrahedron/prism meshes using the converter's wall and farfield conventions are supported. A standalone half model or an unrecognized/open-gap layout needs a separate supported reader and CAD mapping. Native topology closure, positive orientation and a task-specific source geometry check remain prerequisites. Tip widths and control gaps are assessed on the closed lifting-surface reconstruction. Mesh-side comparisons do not supply physical validation of aircraft loads.
