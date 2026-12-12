---
name: gb2ap-su2
description: Run su2 with traceable GB2A-P inputs and controlled outputs.
---

# su2
Installed: SU2 8.6.0 Harrier; SU2_CFD --help inspected during setup.
Executable: `/Users/photoderu/SU2/bin/SU2_CFD`. Version strings and revision identifiers are software metadata, not physical quantities.

## When to use
Use when compressibility, viscosity or pressure distribution requires physics beyond AVL.

## Inputs
Read project/project-baseline.md, project/project-data-rules.md and project/aerodynamic-analysis-methods.md.
Use project/engineering/geometry/ for geometry, project/engineering/data/ for parameters and project/engineering/analysis/ for reviewed case definitions.
These directories currently contain no tool inputs. TODO: create and review task-specific inputs before analysis. Never invent aircraft data to make a command run.

## How to run
From the project root, replace <id> with the assigned task identifier. The following is an exact machine command template, not an already runnable aircraft case:
```sh
cd agents/engineer/work/<id> && /Users/photoderu/SU2/bin/SU2_CFD case.cfg > su2.log
```
Prepare case.cfg from reviewed project/engineering/analysis/ inputs, with explicit scratch output paths and a mesh from project/engineering/geometry/ or its controlled analysis record. Do not treat solver convergence as validation.
Create agents/engineer/work/<id>/ first. Record command, tool version, input hashes, geometry revision and exit status. Check output files, not only exit status.

## Checks before trusting results
Review equations, turbulence model, mesh quality, boundary conditions, units, reference quantities and geometry revision. Check residual and force convergence, mesh/far-field sensitivity and validation evidence.
Give quantities units and sources, distinguish candidates from approved configuration and report uncertainty.

## Where outputs go
Use agents/engineer/work/<id>/ for scratch. Preserve inputs, scripts, logs and outputs backing a change together in project/engineering/analysis/<id>/ through normal ownership, review and gate workflow.
Keep master geometry and regenerated exports under project/engineering/geometry/; identify invalidated analyses in project/engineering/log.md.
Write results/<id>/engineer.md and list every changed project/ file in results/<id>/engineer.files.
