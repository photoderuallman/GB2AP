# AVL lifting surfaces to an SU2 volume mesh

[sweptjet.su2](sweptjet.su2) contains the external fluid around the neutral task 003 wing, horizontal tail and fin. [sweptjet.cfg](sweptjet.cfg) supplies a compressible RANS/SST reference case for that mesh. Keep those files together and use their directory as the working directory. SU2's mesh preprocessor read both the mesh and the physical boundary assignments. No flow iterations were run.

## Qualify or generate a mesh without CFD

**The bundled sweptjet is rejected.** It remains the historical task 003 conversion. The revised converter measures the native file and publishes the requested analysis mesh only if every required check passes. The [full qualification report](sweptjet.quality.json) records the worst cells or nodes for the dual and skewness checks, all thresholds, and missing evidence. The geometry and mesh tables later on this page describe the original export.

From the repository root, use the installed Python environment with NumPy, SciPy and the Gmsh Python module. Set the following shell variables:

```sh
export PYTHONPATH=/opt/homebrew/lib
py=/Users/photoderu/venvs/headroom/bin/python
dir=project/engineering/analysis/006
avl=results/003/GB2A-P-sweptjet/sweptjet.avl
```

Audit an existing mesh without writing to it:

```sh
"$py" "$dir/avl_to_su2.py" --validate-only "$dir/sweptjet.su2" \
  --source-avl "$avl" --case "$dir/neutral-sea-level.json"
```

Generate into a fresh output directory:

```sh
"$py" "$dir/avl_to_su2.py" "$avl" -o /tmp/mesh006-new/sweptjet.su2 \
  --case "$dir/neutral-sea-level.json"
```

Exit 0 means every check passed. Exit 2 identifies failed or unverified criteria. The JSON uses individual PASS, FAIL and UNVERIFIED states. For generation, the ordinary output mesh is withheld until PASS. Use `--keep-candidate` to retain an explicitly named `.candidate.su2` for obtaining independent flow evidence. To qualify that saved candidate, repeat the audit with `--source-avl`, `--case`, `--evidence bundle.json` and optionally `-o qualified.su2`. A basename collision stops publication. Input, software or process errors have a nonzero exit status. Validation of a mesh without its AVL conservatively leaves source-dependent checks unverified.

One Gmsh and BLAS thread, a supervised wall time of 120 s and a 768 MiB worker RSS limit bound the operation on macOS and Linux. The project resource policy budgets 120,000 generated cells or 1,200,000 cells for a read-only audit. Use `--max-cells` to lower the applicable limit. A surface-area estimate rejects over-budget generation before surface meshing. The actual surface triangle count is checked before volume meshing, and the final count before prism insertion. These implementation limits are not aircraft design requirements. No SU2 executable is called by the converter.

### Bounded task 003 diagnostic

The [104,358-cell sweptjet candidate](sweptjet-diagnostic.candidate.su2) is a rejected diagnostic export of the requested AVL. It has 30 layers, a shortest trailing-edge path of 18 triangular cells and minimum clearance of 101.00000006 reference chords. SU2_DEF 8.6.0 read it with no deformation and reported correct interior and surface orientation. Its maximum geometry error over 726 probes is 2.3071% of local chord, exceeding the 1% criterion. At the specific critic point on the outer-wing upper nose, the error is 11.163 mm or 1.861% of its 0.600 m chord. Several cell-quality limits also fail. The [full qualification report](sweptjet-diagnostic.mesh.json) binds the mesh, [geometry probes](sweptjet-diagnostic.geometry.json), [native reader settings](sweptjet-diagnostic-read.cfg), [reader transcript](sweptjet-diagnostic-su2-def.log) and [Gmsh warnings](sweptjet-diagnostic.log) by digest. This candidate cannot serve as a qualified analysis mesh.

To reproduce the bounded attempt with the variables above, use a fresh output directory:

```sh
"$py" "$dir/avl_to_su2.py" "$avl" --chord-cells 1.0 --layers 30 \
  --layer-growth 1.16 --core-growth 0.80 --keep-candidate \
  --case "$dir/neutral-sea-level.json" -o /tmp/mesh006-diagnostic/sweptjet-diagnostic.su2
```

The nominal 22 cells per reference chord require an estimated 1,147,582 wall prisms. The 2 cells per reference chord trial generated enough wall triangles to require 193,680 prisms before the tetrahedral core. Both exceed the 120,000-cell resource budget. The coarser exported candidate improves several individual criteria but worsens geometry representation and cell shape. No tested sweptjet passes the full geometric specification under this budget.

### What the checks measure

The numerical thresholds below come from the task 006 amendment. The converter reads coordinates, volume connectivity and boundary markers from the serialized mesh. It measures each prism column and the entire domain, including the far field.

| Checks | Definition and acceptance |
|---|---|
| 1–3 | SU2's vertex-centered median dual with control-volume boundary areas accumulated per marker. Minimum area-weighted orthogonality ≥30°, max/min sub-volume ≤100 and max/min face area ≤200. Report overall extrema and extrema at prism, tetrahedron and far-field nodes. |
| 4–5 | Maximum normalized face-angle and dihedral-angle deviation from a regular tetrahedron or right equilateral prism ≤0.85. Positive signed tetrahedron volumes and strictly positive Jacobian throughout each linear prism. |
| 6 | Maximum externally measured first off-wall y+ ≤2 at all wall-node/marker pairs. A nominal first height does not supply wall shear. |
| 7–8 | Every wall triangle has a connected column of 30–40 prisms terminating at a tetrahedron. Maximum successive actual height ratio ≤1.2. Heights are projected on the local prism base, with matched vertices. |
| 9–10 | Largest last-prism height divided by adjacent tetrahedron altitude over their common face ≤2, in the requested direction. Across every interior face compare the larger and smaller characteristic lengths V^(1/3), with ratio ≤1.2. The prism check also measures directional growth. |
| 11 | Maximum chordwise spread of each wall facet intersecting a condition-specific shock band ≤0.006 local chord. A full-chord bound can pass conservatively. If it exceeds the limit, an unknown shock location remains UNVERIFIED. `--shock-bands` takes a design JSON such as `{"Wing":[0.4,0.6]}`; that illustrative interval only drives meshing. A reviewed solved-flow band is supplied separately for qualification. |
| 12 | Source upper and lower trailing-edge rails must be distinct. Measure the shortest edge-connected path of wall triangles across each full ruled TE strip. Require ≥9 triangles, the conservative interpretation of “more than 4–8 cells.” Unresolved clipping or missing strip coverage prevents PASS. A sharp input section fails without changing its geometry. |
| 13 | Minimum clearance from actual wall nodes to the six planes of the verified axis-aligned box, divided by AVL reference chord, strictly >100. |
| 14 | Compare final CL and CD in external, comparable, converged medium/fine histories. Require absolute relative differences vs fine <2% for CL and <1% for CD (conservative end of the requested range). Also report absolute drag counts (one count = 0.0001 CD). A numerical absolute count limit is optional until the user specifies “a few.” |

The generation defaults request 35 layers, growth 1.18, 101 reference chords of clearance and curvature refinement at airfoil noses. The generator targets nine thickness intervals on identifiable four-sided trailing-edge CAD faces. Target settings never stand in for measured results. Source-specific probes at 726 upper/lower points include the outer-wing leading edge, retaining the 1% local-chord tolerance. Curvature refinement passed these probes on the historical intermediate mesh and SU2_DEF accepted its orientation. That intermediate still misses the new layer requirements and is not qualified.

### External evidence format

The quality report exposes the fine-mesh digest, the geometry ID (ordered AVL/airfoil content hashes, unit scale and incidence policy) and the case digest (canonical generated RANS configuration with a fixed mesh-name placeholder). The evidence producer must verify the exported solution really used that geometry, fine mesh, physics, boundary data and reference quantities. A source attribution and checksums associate the external artifacts with that declaration. Paths are relative to the bundle. This is the structure, with placeholders for actual data:

```json
{
  "fine_mesh_sha256": "<mesh_sha256>",
  "geometry_id": "<geometry_id>",
  "case_sha256": "<case_sha256>",
  "wall_y_plus": {"path":"wall.csv","sha256":"<hash>","location":"first_off_wall","provenance":"<solver, run, sample mapping>"},
  "shock_bands": {"source":{"path":"shock-record.txt","sha256":"<hash>"},"covers_all_shocks":true,"surface_x_over_c":{"Wing":[0.4,0.6]}},
  "refinement": {
    "converged_same_case":true,
    "refinement_and_convergence_record":{"path":"review.json","sha256":"<hash>"},
    "medium_mesh":{"path":"medium.su2","sha256":"<hash>"},
    "medium_config":{"path":"medium.cfg","sha256":"<hash>"},
    "fine_config":{"path":"fine.cfg","sha256":"<hash>"},
    "medium_history":{"path":"medium.csv","sha256":"<hash>"},
    "fine_history":{"path":"fine.csv","sha256":"<hash>"}
  }
}
```

The example shock interval is illustrative. The y+ CSV requires `marker,wall_node_id,y_plus`, one finite nonnegative value for each zero-based wall-node/marker pair. The checker reads and validates the entire medium mesh, including its boundary shells, topology and signed cells. It compares all marker names, outer box coordinates, and per-wall geometry. Current screening tolerances are 1% of reference chord for wall bounding coordinates and 2% for marker area. Require smaller mean surface spacing on every wall and more tetrahedra and prisms on the fine mesh. Both archived run configurations must match the declared solver setup and name the correct meshes. Only run length, mesh filename and output options may differ.

For this steady case the histories must contain unique `Inner_Iter`, `CL`, `CD` and SU2 log-residual `rms[Rho]` fields. The task screening policy requires strictly increasing iterations and at least 20 terminal samples, all at least three decimal orders below the initial density residual. Relative to the last sample, terminal peak-to-peak CL variation must be below 0.2% and CD variation below 0.1%, one tenth of the respective mesh sensitivity limits. The checker reads the histories and reports these values. The reviewer must also assess iterative convergence of relevant forces and flow variables in the actual study. Missing, malformed, unstable, mismatched or unsupported evidence leaves mesh independence UNVERIFIED.

The referenced `review.json` must describe the mesh-family refinement method, name its reviewer, and bind both meshes, configurations and histories to their actual runs. Its format is:

```json
{
  "schema":"gb2ap-grid-pair-v1",
  "geometry_id":"<geometry_id>",
  "case_sha256":"<case_sha256>",
  "reviewer":"<reviewer>",
  "refinement_method":"<describe actual systematic refinement>",
  "medium":{"mesh_sha256":"<hash>","history_sha256":"<hash>","config_sha256":"<hash>"},
  "fine":{"mesh_sha256":"<hash>","history_sha256":"<hash>","config_sha256":"<hash>"}
}
```

Supply a positive optional `drag_count_limit` in the refinement object if a strict absolute limit applies. Omitting an evidence section leaves its check unverified unless geometry proves the full-chord shock bound. A single history or an estimated y+ cannot qualify the mesh.

Metric definitions follow [SU2 8.6.0 geometry statistics](https://github.com/su2code/SU2/blob/v8.6.0/Common/src/geometry/CPhysicalGeometry.cpp). The method for comparing solutions on successive grids is described in the [NASA spatial convergence guide](https://www.grc.nasa.gov/www/wind/valid/tutorial/spatconv.html).

The [manufactured mesh-pair regression](test_refinement_evidence.py) exercises passing evidence and rejection of truncated meshes, empty reviews, mismatched artifacts or physics, unconverged residuals and unstable forces. Run it with the same Python environment as the converter.

## Geometry interpretation

- `SURFACE` and `SECTION` define stations and chords. The converter interpolates the upper and lower airfoil ordinates with splines and constructs ruled lofts between station wires. A section's thickness points normal to the section sequence projected into the AVL y-z plane. Section breaks use the bisector of adjacent projected span directions. A root on its mirror plane ends in that plane. The reconstruction caps exposed ends and closes blunt trailing edges with their supplied thickness. Surface intersections are fragmented in OpenCASCADE. The external volume retains the union of exposed skins, including the joined tail intersection.
- Supported profiles are inline `AIRFOIL`, Selig-style relative `AFILE` and four-digit `NACA`. Profiles must have positive thickness and normalized single-valued upper and lower branches. Positive `SCALE`, `TRANSLATE` and `YDUPLICATE` are supported. Each sample airfoil uses its embedded coordinates. The [AVL primer](https://web.mit.edu/drela/Public/web/avl/AVL_User_Primer.pdf) specifies how `ANGLE` and section incidence modify flow tangency. Default `--incidence avl` retains AVL's chord geometry, including the horizontal tail with its −2° tangency offset. Optional `--incidence rotate` physically rotates the thick section about its leading edge by that angle. This selects a physical mounting interpretation.
- Control names common to adjacent stations delimit the control span. The upper, lower, trailing/leading edge and exposed end skins are partitioned at the interpolated hinge fraction. Corresponding moving and fixed patches share nodes along the neutral hinge. Negative hinge fractions denote a leading-edge device. Source and mirrored controls have separate markers. Gains, hinge vectors and duplication signs are retained in the JSON record for identification. The converter models the fixed neutral state. AVL supplies no rigid hardware, finite hinge gaps, seals, mechanism travel or actual operating deflections.
- The converter rejects unsupported directives and reports missing profiles. Examples include `BODY`/`BFILE`, image-symmetry headers, cropped profiles, dissimilar hinge fractions at the same section, and `DESIGN` variables. Distinct controls with a common hinge on the same interval form one combined patch. The sample needs none of those exclusions. The converter handles the geometry-bearing subset documented here.
- The input omits the fuselage, nacelles, inlet, pylons and installed propulsion geometry. The modeled wing includes the source model's center bridge. TODO: supply reviewed exterior and intersection geometry for a whole-aircraft case. Internal structure needs representation only where it bounds the chosen fluid domain. [Task 003 scope](../003/README.md)

## Mesh, markers and flow case

The mesher uses a far-field box, an unstructured tetrahedral core and a graded prism stack on every aircraft wall triangle. The size field increases away from the aircraft. Extrusion uses a shared direction at each wall vertex. Columns near tight intersections shorten locally when the requested thickness would compromise a cell. The native writer uses SU2's prism ordering and inward-pointing boundary normals. [SU2 native mesh format](https://su2code.github.io/docs_v7/Mesh-File/) · [Gmsh manual](https://gmsh.info/doc/texinfo/gmsh.html)

| Measured quantity | Swept-jet output | Source |
|---|---:|---|
| Nodes, tetrahedra, triangular prisms | 480,544 nodes, 227,708 tetrahedra, 870,584 prisms | [On-disk validation](sweptjet.mesh.json) |
| Closed boundary shells | 1 far-field shell, 2 solid shells bounding 1 connected fluid region | [Topology checks](sweptjet.mesh.json) |
| Boundary patches | 12 wall markers and 1 far-field marker | [SU2 marker readback](su2-def.log) |
| Nominal surface edge and far-field clearance | 0.07526 m and 112.64 m | [Mesher settings and CAD bounds](sweptjet.mesh.json) |
| Prism stack | 26 layers per wall triangle, growth ratio 1.35 (dimensionless) | [Layer settings](sweptjet.mesh.json) |
| First spacing projected onto each incident wall face | 0.00519–1.987 µm | [Actual layer geometry](sweptjet.mesh.json) |
| Total column extrusion | 1.080–13.887 mm, with 80 columns clipped locally | [Actual layer geometry](sweptjet.mesh.json) |
| Minimum tetrahedron volume and minimum prism Jacobian | 1.205 × 10⁻⁷ m³ and 1.057 × 10⁻¹¹ m³ | [Cell checks](sweptjet.mesh.json) |
| Tetrahedron mean-ratio quality | minimum 0.0421, first percentile 0.4472, median 0.8186, all dimensionless | [Cell checks](sweptjet.mesh.json) |

The case uses the diagnostic Mach 0.30 (dimensionless) from the AVL header. The explicit test condition uses zero geometric angle of attack and sideslip (0° each), standard sea-level static pressure of 101,325 Pa and static temperature of 288.15 K. The supplied profile uses an illustrative turbulence intensity of 5% and turbulent-to-molecular viscosity ratio of 10 (dimensionless), from the SU2 template. The case uses standard air, Sutherland viscosity, a steady SST closure, adiabatic stationary no-slip walls and a compressible far-field boundary. Reference area is 34.246525792 m², reference chord is 1.655706488 m, and the moment origin is (5.297356338 m, 0 m, 0 m) in AVL axes. The test condition keeps all controls neutral and differs from the trimmed elevator in task 003. [Condition profile](neutral-sea-level.json) · [Generated CFG](sweptjet.cfg) · [SU2 v8.6.0 template](https://github.com/su2code/SU2/blob/v8.6.0/config_template.cfg) · [Input geometry](../003/sweptjet.avl)

## Validation and limits

The converter rereads the serialized node, cell and marker tables. It checks index range, repeated vertices, positive tetrahedron volumes and the prism Jacobian throughout each linear wedge. Every interior face must occur twice with opposite winding. Every exterior face must occur exactly once in the markers. Edge incidence and winding must close both the far-field and solid shells. The cell adjacency graph must be connected. [Validation code](su2_mesh.py) · [Results and hashes](sweptjet.mesh.json)

The fixture-specific geometry check compares upper and lower source ordinates at 44 points on fixed and control skins, including both mirrored halves and every span interval. The largest measured distance to the intended marker was 1.73 mm, or 0.151% of local chord when expressed as the maximum relative distance across all probes. The diagnostic tolerance was 1% of local chord. These are spot checks. [Probe locations and distances](sweptjet.geometry.json)

The separate reader check used SU2_DEF 8.6.0 in a scratch directory with a link to the delivered mesh and the [no-deformation check configuration](mesh-read.cfg). It recognized every wall and far-field boundary, reported all volume and surface elements correctly oriented, and exited successfully. To reproduce it, copy `mesh-read.cfg` and `sweptjet.su2` to an empty directory, change into it, and run `OMP_NUM_THREADS=1 SU2_DEF mesh-read.cfg`. The two convergence-monitor warnings came from the mesh utility's empty history-field selection. [SU2_DEF transcript](su2-def.log)

Gmsh reported one ill-shaped tetrahedron. All cells passed the positive-volume or positive-Jacobian tests. Wall-adjacent heights, solution convergence, shock and wake resolution, and force accuracy still need assessment at the intended condition. TODO: establish the operating Mach, attitude, atmosphere and control settings for the intended case. TODO: check achieved wall y+, local quality near junctions, boundary-layer coverage and sensitivity to mesh density and far-field distance. TODO: validate integrated loads against appropriate reference or test data before using them for aircraft decisions. [Project methods](../../../aerodynamic-analysis-methods.md) · [SU2 external aerodynamics example](https://su2code.github.io/tutorials/Turbulent_ONERAM6/)
