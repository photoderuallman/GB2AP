---
name: gb2ap-freecad
description: Run freecad with traceable GB2A-P inputs and controlled outputs.
---

# freecad
Installed: FreeCAD 26.3.0, revision 20261203; freecadcmd --version inspected in an interactive login shell.
Executable: `freecadcmd`. Version strings and revision identifiers are software metadata, not physical quantities.

## When to use
Use freecadcmd for parametric geometry, shape checks and controlled exports.

## Inputs
Read project/project-baseline.md, project/project-data-rules.md and project/aerodynamic-analysis-methods.md.
Use project/engineering/geometry/ for geometry, project/engineering/data/ for parameters and project/engineering/analysis/ for reviewed case definitions.
These directories currently contain no tool inputs. TODO: create and review task-specific inputs before analysis. Never invent aircraft data to make a command run.

## How to run
From the project root, replace <id> with the assigned task identifier. The following is an exact machine command template, not an already runnable aircraft case:
```sh
zsh -lic 'freecadcmd agents/engineer/work/<id>/build.FCMacro'
```
freecadcmd resolves via ~/.zshrc to /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd. Use a reviewed macro; it must explicitly load inputs, save outputs and exit. Do not use GUI-only calls in the headless macro. No master model or export macro exists yet.
Create agents/engineer/work/<id>/ first. Record command, tool version, input hashes, geometry revision and exit status. Check output files, not only exit status.

## Checks before trusting results
Check source parameters, units, coordinate conventions, recompute status, shape validity, topology and export consistency. Verify resulting dimensions against the authoritative inputs.
Give quantities units and sources, distinguish candidates from approved configuration and report uncertainty.

## Where outputs go
Use agents/engineer/work/<id>/ for scratch. Preserve inputs, scripts, logs and outputs backing a change together in project/engineering/analysis/<id>/ through normal ownership, review and gate workflow.
Keep master geometry and regenerated exports under project/engineering/geometry/; identify invalidated analyses in project/engineering/log.md.
Write results/<id>/engineer.md and list every changed project/ file in results/<id>/engineer.files.
