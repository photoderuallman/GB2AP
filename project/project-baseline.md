# GB2A-P project baseline

Status: requirements baseline for research and planning, approved in conversation on 2026-12-06. Aircraft design and certification status: concept only.

## Mission and intent

| Item | Baseline | Status |
| --- | --- | --- |
| Occupancy | Two seats total, with two people and baggage for the reference mission | Confirmed |
| Reference mission | Nonstop Dublin to New York with two people and baggage, landing with a defined fuel reserve | Confirmed in principle; airport, payload masses, reserve rule and weather cases remain to be set |
| Design range | 7,000-8,000 km | Confirmed target; calculation conditions to be formalized |
| Cruise | Mach 0.8-0.83 transonic target | Confirmed target; cruise altitude and usable speed schedule to be derived |
| Power plant | Open design variable | Select by mission performance, installation, visual and technical requirements, and certification path |
| Development endpoint | Complete development cycle to a certified aircraft | Confirmed objective, not current status |
| Regulatory priority | EASA CS-23 as starting basis; FAA validation later | Confirmed priority; actual certification basis must be agreed with EASA |
| Design character | Human-first, high comfort and visual coherence, with safety and quality protected | Derived from Apple Notes |

The 7,000-8,000 km range is more demanding than the Dublin-New York example route. The orchestrator should treat the route as a representative mission and test the full stated design range at the confirmed cruise target with payload and reserve assumptions made explicit.

## Certification interpretation to check early

The [local EASA CS-23 publication](../sources/01-certification/easa-cs23-amd6-amcgm5-2026.pdf) is CS Amendment 6 / AMC-GM Issue 5 (May 2026). CS 23.2005 distinguishes levels by **passenger seating configuration**, not total people aboard. A two-seat layout with one pilot and one passenger would ordinarily fall under Level 1 (0-1 passenger), subject to the final configuration; older Notes saying Level 2 or Level 3 conflict with this baseline. The CS-23 normal-category mass ceiling of 8,618 kg is a critical early design gate. High-speed classification depends on the applicable operating speed limits, including M_MO > 0.6. None of these classifications is a type-certification decision yet.

The Notes' CS-23 Amendment 4 paragraph numbers should be retained as history and mapped to the current CS-23 requirements and accepted means of compliance. Some text in the cabin note refers to propellers and reciprocating-engine controls while other notes anticipate a turbofan. Those passages are research prompts, not selected architecture.

## Basic aerodynamic and performance model

Use the following as a data dictionary and model structure, not as filled-in GB2A-P results:

| Symbol | Meaning | Required evidence |
| --- | --- | --- |
| M = V/a | Mach number at each flight condition | Atmosphere, temperature and speed schedule |
| q = rho V^2 / 2 | Dynamic pressure | Atmosphere and speed |
| L = q S C_L | Lift | Wing reference area, coefficient and condition |
| D = q S C_D | Drag | Method and validation over Mach, lift and Reynolds number |
| C_D = C_D0 + k C_L^2 + C_D,wave + corrections | Early drag accounting | Calibrated parasite/induced terms and transonic wave-drag treatment |
| W/S | Wing loading | Takeoff, landing, climb, cruise and stall constraints |
| T/W or P/W | Propulsion sizing ratio | Installed performance at takeoff, climb, cruise and failure cases |
| L/D | Aerodynamic efficiency | Cruise condition; distinguish aircraft from isolated wing |
| Fuel fraction | Mission fuel divided by takeoff mass | Mission integration and reserves |

The classical jet Breguet range relation is useful for first screening, but its assumptions must be stated and a segmented mission model must replace it for a serious design. Vortex-lattice or potential-flow results alone do not establish transonic wave drag, shock/boundary-layer behavior, buffet, or flutter margins. The [local MIT aerodynamics course](../sources/03-aerodynamics/16.100-fall-2005/pages/index.html), [NASA transonic airfoil study](../sources/03-aerodynamics/nasa-transonic-airfoils-2020.pdf), and [NASA transonic flutter study](../sources/03-aerodynamics/nasa-transonic-flutter-2024.pdf) form the first method chain.

## First development gates

1. **Requirements:** fix seats, payload mass and baggage, airports, range definition, cruise condition, reserve and diversion assumptions, runway and weather envelope, comfort measures, and operational concept.
2. **Feasibility:** close a mass, fuel, aerodynamic and propulsion sizing loop for Mach 0.8-0.83 and 7,000-8,000 km, with an explicit 8,618 kg CS-23 mass check.
3. **Configuration trades:** compare candidate propulsion and airframe configurations using installed performance, mass, fuel, drag, cabin layout, noise, maintainability, and certification burden.
4. **Preliminary design:** develop loads, structure, aeroelasticity, systems architecture, safety assessment, human factors, and high-fidelity aerodynamic validation.
5. **Certification programme:** establish the agreed basis and means of compliance, configuration control, analysis and test plans, conformity, flight test and continued-airworthiness artifacts with EASA.

Manufacturer context illustrates why the feasibility gate comes first: the [Embraer Phenom 300E](../sources/07-benchmarks/embraer-phenom-300e-brochure-2025.pdf) lists Mach 0.80 and 3,723 km under its stated five-occupant range assumptions, while the [Dassault Falcon 2000LXS](../sources/07-benchmarks/dassault-falcon-2000lxs.txt) lists 7,408 km and a 19,414 kg maximum takeoff weight. These are comparison points with different configurations and test conditions, not a conclusion about GB2A-P.
