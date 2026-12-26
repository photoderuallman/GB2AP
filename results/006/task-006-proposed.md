# Task 006

## Request

Write a python script that will procceed data aabout airplane from .avl configuration file to .su2 mesh file, considering all physical parameters for complete CFD analysis of viscous compressed flow in SU2 using RANS. Script's input: .avl file with all configuration of airplane's aerodynamical shapes with their airfoils and controls (wings, stabs and fin, including flaps, ailerons, rudders, etc.). Script's output: fully written and compiled .su2 file that translates the same geometry as .avl do, all shapes are closed, full legit viscous compressible flow RANS CFD analysis is possible using this file wihtout editing anything. File must consider all structures, boundaries (markers) and far-field domain. For test, take the /Users/photoderu/Desktop/GB2AP/results/003/GB2A-P-sweptjet/sweptjet.avl file and procced it through the script, then validate the output .su2 file. Do NOT start CFD analysis in SU2 with output file.

## Goals

- Implement a Python AVL to SU2 volume-mesh converter for available lifting-surface geometry, airfoils, controls, wall markers, and far-field domain.
- Generate and validate a mesh from the specified task 003 AVL input without launching CFD.
- Identify data absent from AVL that prevents a defensible claim of a complete aircraft or ready-to-run compressible viscous RANS case; record each as TODO rather than inventing it.

## Agents

- engineer: owns conversion code, mesh generation, validation, and technical limitations.
- critic: checks implementation, evidence, and scope after engineer finishes.
- Certifier review omitted at the user's explicit direction.

## Context

- project/project-baseline.md
- project/project-requirements.md
- project/project-state.md
- project/project-data-rules.md
- project/aerodynamic-analysis-methods.md
- project/engineering/analysis/003/README.md
- results/003/GB2A-P-sweptjet/sweptjet.avl

## Pre-existing state

- Baseline commit: `1e944dc Models optimization`; project baseline is tracked.
- Existing modified project files: `project/design/log.md`, `project/engineering/log.md`.
- Existing untracked work: `project/engineering/analysis/`, `project/engineering/data/`, `project/engineering/geometry/`, prior task artifacts and reviews; preserve all.
- Existing modified metadata and `.DS_Store` files are unrelated. Index was empty before dispatch.

## User amendment · 2026-12-23

> Proceed task 006. Explore task 006 knowledge, context, task and output. New requirement: converter script must output high-quality ready-for-analysis .su2 mesh. Mesh must be qualified in cell quality as far as in boundary layer and domain (far-filed). Quality parameters that output mesh must pass:
>     1. Orthogonality angle minimum must be at least 30 degrees
>     2. CV Sub-Volume Ratio maximum not larger than 100
>     3. CV Face Area Aspect Ratio maximum not larger than 200
>     4. Skewness not more than 0.85
>     5. No negative or zero volumes
>     6. y+ first cell no more than 2
>     7. 30-40 prism layers
>     8. Prism growth-rate equals or less than 1.2
>     9. Last prism ÷ first tetrahedron size no more than 2
>     10. Neighbor size ratio (overall growth) equals or less than 1.2
>     11. Chord wise spacing at the shock no more than 0.6% chord 
>     12. Trailing edge is blunt and more than 4-8 cells
>     13. Far-field distance more than 100
>     14. Mesh independence (ΔCL, ΔCD from medium to fine): ΔCD < 1–2% (a few drag counts), ΔCL < 2%
> Make script checking all that data inside of it automatically, without running CFD or doing high-capacity processes.

Clarification: far-field distance is more than 100 reference chord lengths. Keep achieved y+ and mesh independence explicitly unverified without external solved-flow evidence; do not claim readiness from a geometric proxy. Preserve the unrelated local edits in `history.csv` and `sweptjet.cfg`. Address the existing task 006 critic finding in this continuation. Run critic and certifier under the current orchestration rule.
