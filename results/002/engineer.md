# Task 002 · Engineering report

## What I did

Compared the designer’s forms using published, paired speed and fuel-flow data for civil twin and single turbofans, a turboprop and a diesel piston. Calculated the geometry’s outer fuel-volume bound and screened range, reserves, empty mass and a westbound wind case. Recorded the study in [the estimation report](../../project/engineering/analysis/002/study.md).

## Changes

- `project/engineering/analysis/002/study.md` → feasibility report, source references, assumptions and decision.
- `project/engineering/analysis/002/screen.py` → reproducible calculation using Python’s standard library.
- `project/engineering/log.md`, `project/design/log.md` → study and form comparison entries.
- `results/002/feasibility.md` → form proposals accepted for analysis.

## Key numbers

The central 8,500 kg swept-jet screening case for direct Dublin–JFK needs 4,400 kg usable takeoff fuel, comprising 5.50 m³, and leaves 3,874 kg equipped mass after allocating 226 kg to occupants and bags. The exposed reference-wing envelope totals only 4.06 m³ before structure or systems. The most aggressive jet trial reaches 5,710 km centrally and 7,090 km in the optimistic still-air sensitivity. All values and conditions come from the [study](../../project/engineering/analysis/002/study.md) and [code](../../project/engineering/analysis/002/screen.py).

## Assumptions

Analogue cruise efficiency, a 3% off-cruise mass allowance, diversion over 100 NM, a 45 min cruise-equivalent reserve, and zero or 50 kt headwind are explicit study conditions. The seat count and 2 m³ luggage cap are the user’s constraints. The bare model provides no engine installation or fuselage packaging definition.

## Open doubts

Mass and usable tank volume do not yet close simultaneously on a dimensioned airframe. Installed thrust, wave drag, transonic stability, structural weight, system reserves and oceanic diversion capability require evidence. Level 2 conflicts with the seat count. [EASA CS 23.2005](https://www.easa.europa.eu/en/document-library/easy-access-rules/online-publications/easy-access-rules-normal-category-CS-6-AMC-GM-5?erules-id=ERULES-1963177438-6869)
