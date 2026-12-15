# AVL lifting surfaces to an SU2 volume mesh

[sweptjet.su2](sweptjet.su2) contains the external fluid around the neutral task 003 wing, horizontal tail and fin. [sweptjet.cfg](sweptjet.cfg) supplies a compressible RANS/SST reference case for that mesh. Keep those files together and use their directory as the working directory. SU2's mesh preprocessor read both the mesh and the physical boundary assignments. No flow iterations were run.

## Reproduce the conversion

Run from the repository root. This machine has Python 3.13.14, NumPy 2.4.6 and SciPy 1.17.1 in the indicated environment. Homebrew supplies the Gmsh 4.15.2 Python module. Other machines can run the same scripts with an environment containing Python 3.11 or later, NumPy, SciPy and the Gmsh Python package with OpenCASCADE support. Keep the four converter modules together.

```sh
export PYTHONPATH=/opt/homebrew/lib
mesh_python=/Users/photoderu/venvs/headroom/bin/python
converter=project/engineering/analysis/006/avl_to_su2.py
case_dir=project/engineering/analysis/006
input_avl=results/003/GB2A-P-sweptjet/sweptjet.avl
out_dir=$(mktemp -d)
"$mesh_python" "$converter" "$input_avl" -o "$out_dir/sweptjet.su2" \
    --case "$case_dir/neutral-sea-level.json"
"$mesh_python" "$converter" --validate-only "$out_dir/sweptjet.su2"
"$mesh_python" "$case_dir/check_sweptjet.py" "$input_avl" "$out_dir/sweptjet.su2"
```

With only an AVL path the script writes a mesh and validation report beside the input. Supply `-o` for another destination. The optional JSON provides dimensional flow conditions for the companion CFG. Its Mach field can override the AVL header. The converter refuses to replace existing output files. The sample uses metres per AVL length unit from the [task 003 geometry record](../003/README.md). For other units set `--metres-per-unit` explicitly. Run `--help` for mesh spacing, far-field clearance and incidence options.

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
