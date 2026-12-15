# Task 004 · Swept jet with 45% usable fuel

## What I did

Created and replayed the AVL geometry, takeoff mass model and native steady run cases for task 002's second swept-jet trial. The cases show a full-fuel reference plus the beginning and end of the modeled primary leg. [Package guide](../../project/engineering/analysis/004/README.md)

## Changes

- `project/engineering/analysis/004/` → self-contained AVL inputs, batch commands, documentation, input checksums, solver transcript and total and strip forces for each case.
- `project/engineering/log.md` → appended task 004 engineering record.
- `results/004/engineer.zip` → portable distribution with the same inputs and evidence.

## Key numbers

The task 002 budget assigns 4,449 kg to equipped mass, 226 kg to occupants and luggage, and 3,825 kg to usable fuel at an 8,500 kg gross mass. The mission screen gives 3,580 km ground range in a constant 50 kt primary-leg headwind at 475 kt TAS with modeled diversion and holding fuel retained. AVL 3.52 solved at 8,500 kg, 8,245 kg and 5,161.57 kg. Lift reconstructed from each printed force report balances weight within 1.4 N. [Mission screen](../../project/engineering/analysis/002/study.md#swept-jet-near-the-mass-ceiling) · [Case inputs and checks](../../project/engineering/analysis/004/README.md)

## Assumptions

The S32 lifting surfaces retain the task 003 master coordinates and discretization. The mass model uses the analytical wing quarter-chord as a common CG. Cruise cases use standard atmosphere at 11 km and the task 002 analogue speed. The task 002 equation reserves 185.2 km of diversion and 0.75 h of cruise-equivalent holding. [Package guide](../../project/engineering/analysis/004/README.md)

## Open doubts

TODO: substantiate the 4.78 m³ usable tank volume, 4,449 kg equipped mass and physical CG. Establish installed propulsion, complete drag and transonic behavior before treating the model range as aircraft performance. [Study and model limits](../../project/engineering/analysis/004/README.md)
