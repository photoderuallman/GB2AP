---
name: gb2ap-gmsh
description: Run gmsh with traceable GB2A-P inputs and controlled outputs.
---

# gmsh
Installed: Gmsh 4.15.2-git; gmsh --version inspected during setup.
Executable: `/opt/homebrew/bin/gmsh`. Version strings and revision identifiers are software metadata, not physical quantities.

## When to use
Use to mesh reviewed geometry for a chosen analysis.

## Inputs
Read project/project-baseline.md, project/project-data-rules.md and project/aerodynamic-analysis-methods.md.
Use project/engineering/geometry/ for geometry, project/engineering/data/ for parameters and project/engineering/analysis/ for reviewed case definitions.
These directories currently contain no tool inputs. TODO: create and review task-specific inputs before analysis. Never invent aircraft data to make a command run.

## How to run
From the project root, replace <id> with the assigned task identifier. The following is an exact machine command template, not an already runnable aircraft case:
```sh
/opt/homebrew/bin/gmsh agents/engineer/work/<id>/mesh.geo -3 -format su2 -o agents/engineer/work/<id>/mesh.su2
```
The -3 flag requests a volume mesh (Gmsh command option, not aircraft data). A suitable mesh.geo must already define the reviewed domain and physical groups. Do not assume this generic volume command creates a suitable viscous boundary-layer mesh.
Create agents/engineer/work/<id>/ first. Record command, tool version, input hashes, geometry revision and exit status. Check output files, not only exit status.

## Checks before trusting results
Check geometry validity, scale, surface normals, watertightness, physical boundary groups, cell quality, boundary layers and solver compatibility. Perform a mesh-sensitivity study.
Give quantities units and sources, distinguish candidates from approved configuration and report uncertainty.

## Where outputs go
Use agents/engineer/work/<id>/ for scratch. Preserve inputs, scripts, logs and outputs backing a change together in project/engineering/analysis/<id>/ through normal ownership, review and gate workflow.
Keep master geometry and regenerated exports under project/engineering/geometry/; identify invalidated analyses in project/engineering/log.md.
Write results/<id>/engineer.md and list every changed project/ file in results/<id>/engineer.files.
