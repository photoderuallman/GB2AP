# Task 003 · AVL package

## What I did

Created the lifting-surface inputs for the optimistic swept twin-jet screening case, ran AVL 3.52 on two grids, then reloaded the delivered files from a clean directory and checked the three force reports against aircraft weight. [Package guide and evidence](../../project/engineering/analysis/003/README.md)

## Changes

- `project/engineering/geometry/003/sweptjet.avl` → master lifting-surface geometry.
- `project/engineering/analysis/003/` → portable geometry export, mass budget, three saved native run cases, command file, instructions, checksums and force evidence.
- `project/engineering/log.md` → task entry after the existing task 002 entry.
- `results/003/engineer.zip` → portable distribution of the analysis package.

## Key numbers

The retained screening budget comprises 3,599 kg equipped mass, 226 kg occupants and luggage and 4,675 kg fuel. The 8,500 kg full-gross mass is used in each trial. The candidate uses 32° quarter-chord sweep, 34.246526 m² modeled projected area and 22.486659 m span. AVL 3.52 converged the Mach 0.30, 0.80 and 0.83 cases on 1,512 vortex elements. All three printed lift results balance weight within 1 N. [Study](../../project/engineering/analysis/002/study.md) · [Run record](../../project/engineering/analysis/003/README.md)

## Assumptions

A continuous centerline lifting surface approximates through-body carryover. All mass items sit at the projected wing's chord-weighted quarter-chord for moment reference. The tails retain their reference locations. The two high-Mach diagnostic cases adopt standard atmosphere at 11 km geopotential altitude. [Case definitions](../../project/engineering/analysis/003/README.md)

## Open doubts

TODO: establish physical CG, inertia tensor, engine installation and usable tank volume. Determine wing-body and nacelle forces, viscous and shock-induced drag and buffet at target cruise conditions before revisiting range. The package defines a provisional static study and makes no certification change. [Study limits](../../project/engineering/analysis/003/README.md)
