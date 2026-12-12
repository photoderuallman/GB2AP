---
name: gb2ap-avl
description: Run avl with traceable GB2A-P inputs and controlled outputs.
---

# avl
Installed: AVL 3.52; executable banner inspected during setup.
Executable: `/Users/photoderu/AVL/bin/avl`. Version strings and revision identifiers are software metadata, not physical quantities.

## When to use
Use for early lifting-surface arrangement, trim and stability within vortex-lattice validity. Do not infer total transonic drag, shocks, separation or range.

## Inputs
Read project/project-baseline.md, project/project-data-rules.md and project/aerodynamic-analysis-methods.md.
Use project/engineering/geometry/ for geometry, project/engineering/data/ for parameters and project/engineering/analysis/ for reviewed case definitions.
These directories currently contain no tool inputs. TODO: create and review task-specific inputs before analysis. Never invent aircraft data to make a command run.

## How to run
From the project root, replace <id> with the assigned task identifier. The following is an exact machine command template, not an already runnable aircraft case:
```sh
/Users/photoderu/AVL/bin/avl < agents/engineer/work/<id>/commands.txt > agents/engineer/work/<id>/avl.log
```
commands.txt must load the reviewed project/engineering/geometry/ model and end with QUIT. Configure every report filename explicitly into scratch; never run an invented case. The PATH launcher /Users/photoderu/bin/avl starts XQuartz; use the underlying executable for non-graphical batch operation.
Create agents/engineer/work/<id>/ first. Record command, tool version, input hashes, geometry revision and exit status. Check output files, not only exit status.

## Checks before trusting results
Review axes, units, reference area/chord/span, moment centre, mass/CG, airfoil and control definitions, discretization convergence and method validity. Independently check force balances.
Give quantities units and sources, distinguish candidates from approved configuration and report uncertainty.

## Where outputs go
Use agents/engineer/work/<id>/ for scratch. Preserve inputs, scripts, logs and outputs backing a change together in project/engineering/analysis/<id>/ through normal ownership, review and gate workflow.
Keep master geometry and regenerated exports under project/engineering/geometry/; identify invalidated analyses in project/engineering/log.md.
Write results/<id>/engineer.md and list every changed project/ file in results/<id>/engineer.files.
