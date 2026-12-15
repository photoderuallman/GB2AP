# GB2A-P — current conceptual and technical report

**As of 13 December 2026.** This report describes the latest supported project state in `project/` and checks time-sensitive public facts against current primary sources. It is an assessment of a concept, not an approved configuration, performance claim or finding of regulatory compliance.

## Project statement

GB2A-P is a proposed private aircraft for **two seats total**, carrying two people and baggage on a reference nonstop Dublin–New York flight with a defined landing fuel reserve. The design target is **7,000–8,000 km range** and **Mach 0.8–0.83 cruise**. The intended endpoint is a certified aircraft, with EASA CS-23 as the starting certification direction and possible FAA validation later. The power plant and physical configuration remain open. The intended experience is human-first: comfort, visibility, quietness, access, quality and a coherent appearance while meeting safety and airworthiness requirements. These are project targets and design intent, not demonstrated aircraft capability. Sources: [baseline](../../project/project-baseline.md), [requirements](../../project/project-requirements.md), [concept](../../project/project-concept.md).

The reference city pair does not define the range requirement. The longer range target must be assessed at a specified payload, speed schedule, atmosphere, route or still-air convention, diversion and reserve policy. **TODO:** choose exact airports, route and operational cases; define the payload masses, fuel reserve, alternates, runway and weather envelope, cruise altitude and usable speed schedule. Source: [requirements](../../project/project-requirements.md).

## Current development state

The project has an approved requirements-level baseline and a concept philosophy. It does **not** have an approved airframe layout, dimension set, mass breakdown, center-of-gravity envelope, aerodynamic polar, installed propulsion selection, fuel capacity, structural design, safety assessment, test result or EASA-agreed compliance programme in the available project record. No range, speed or payload performance has been demonstrated for GB2A-P. This is the present evidence boundary, not a judgment that the targets are impossible. Source: [development state](../../project/project-state.md).

### Current requirements and their status

| Item | Current statement | Status |
| --- | --- | --- |
| Occupancy | Two seats total; reference flight carries two people and baggage | Confirmed requirement; loading cases undefined |
| Reference mission | Dublin–New York nonstop, landing with a defined fuel reserve | Confirmed in principle; airports, route, winds and reserve undefined |
| Design range | 7,000–8,000 km | Target; conditions and proof absent |
| Cruise | Mach 0.8–0.83 | Target; altitude and speed schedule undefined |
| Propulsion | Open | No engine or energy architecture selected |
| Certification | EASA CS-23 starting direction, FAA validation later | Programme intent; authority-agreed basis absent |
| Occupant experience | Human-first comfort and visual coherence | Intent; measurable criteria absent |

Source for all rows: [requirements register](../../project/project-requirements.md).

## Concept and configuration

The strongest design principle is to establish the occupant package early: seating and restraints, reach, outward view, access and egress, baggage, pressure and oxygen, acoustics, thermal comfort and flight-deck workload. Those requirements must then be iterated with structure, aerodynamics, systems and fuel volume. Neither the cabin shape nor the exterior form has been frozen. Sources: [concept](../../project/project-concept.md), [form and systems map](../../project/project-form-and-systems.md).

The current concept points toward a light, visually uncluttered exterior and a clear forward view, but glazing, windshield support and door design are undecided. Any panoramic glazing concept needs a pressure-vessel load path, optical and visibility assessment, environmental control, impact protection, emergency egress and inspection strategy. EASA CS 23.2600 requires the pilot compartment, including view, to support crew duties throughout the operating envelope without excessive concentration, skill, alertness or fatigue; it does not establish that a specific GB2A-P glazing concept complies. Sources: [form and systems map](../../project/project-form-and-systems.md), [EASA CS 23.2600](https://www.easa.europa.eu/en/document-library/easy-access-rules/online-publications/easy-access-rules-normal-category-CS-6-AMC-GM-5?erules-id=ERULES-1963177438-7100).

Wing and tail arrangement, high-lift devices, landing gear, pressure vessel, propulsion installation and fuel arrangement are all open design variables. The available record supports evaluating them together, because each changes the mass, drag, balance, low-speed performance, engine installation and certification evidence. Adjustable boarding height, synthetic vision and emergency automation are concepts for trade study, with no selected implementation or approved safety case. Source: [form and systems map](../../project/project-form-and-systems.md).

## Technical feasibility assessment

**Present verdict: undetermined.** The range and speed targets are unusually demanding in combination with the proposed EASA CS-23 path, but no closed GB2A-P sizing loop exists. The first technical gate is a consistent calculation of takeoff mass, empty mass, occupants and baggage, usable fuel or energy, installed propulsion performance, whole-aircraft drag and mission fuel including reserves. Each result must identify the configuration, conditions, method, uncertainty and review state. Sources: [baseline](../../project/project-baseline.md), [data rules](../../project/project-data-rules.md).

The sizing work should explicitly test the **8,618 kg maximum certified takeoff mass** limit for CS-23 normal-category aeroplanes. This is a regulatory scope threshold, not a GB2A-P estimated mass. A concept exceeding that mass would require re-examination of the intended certification route. Source: [EASA CS 23.2005(a)](https://www.easa.europa.eu/en/document-library/easy-access-rules/online-publications/easy-access-rules-normal-category-CS-6-AMC-GM-5?erules-id=ERULES-1963177438-20355).

### Aerodynamics and flight performance

The design needs an aircraft-level drag and lift model across climb, cruise, descent and low-speed flight. Wing loading and installed thrust or power must close against takeoff, landing, climb, stall, cruise, engine-failure and reserve cases, as applicable to the selected configuration and basis. At the target transonic Mach number, wave drag, shock and boundary-layer interaction, buffet and aeroelastic margins cannot be inferred from a simple vortex-lattice result. A classical jet Breguet relation can screen early sensitivities, but a segmented mission model with atmosphere, speed schedule, winds, climb/descent and reserves is needed to support a range claim. Sources: [baseline](../../project/project-baseline.md), [aerodynamic methods](../../project/aerodynamic-analysis-methods.md).

The project method plan assigns AVL to early lift distribution, trim, stability and induced-drag trends within its assumptions. SU2 can support compressible-flow studies of selected candidate geometries after its release, mesh, turbulence model, convergence, reference geometry and validation cases are fixed. Neither software has produced an approved GB2A-P result in the current record. Low-speed separation, icing, buffet, flutter and loads need their own suitable analyses and tests. Source: [aerodynamic methods](../../project/aerodynamic-analysis-methods.md).

**TODO:** establish wing and fuselage reference geometry, mass cases, center of gravity, atmosphere and cruise schedule, whole-aircraft drag model, propulsion deck and a mission integration model before asserting range or runway performance. Source: [development state](../../project/project-state.md).

### Propulsion and energy

The power plant is deliberately unselected. Selection requires evidence for installed performance across takeoff, climb, cruise and failure cases; fuel or energy mass and volume; inlet/exhaust or propeller integration; fire protection; noise; maintainability; and the certification path. Engine count, architecture and supplier are therefore open. A fuel fraction or engine brochure figure alone would not demonstrate the reference mission or design-range target. Sources: [baseline](../../project/project-baseline.md), [form and systems map](../../project/project-form-and-systems.md).

### Structures, systems and occupant safety

The next integrated design must define a load path for wing, fuselage, glazing, doors, landing gear and engine mounts; pressure cycles and crashworthiness; fatigue and damage tolerance; and flutter and control-surface interactions. It must also define electrical, fuel, environmental, oxygen, ice-protection, flight-control, navigation, communication and alerting architectures with failure analysis and continued-airworthiness provisions. These are work packages, not designs already completed. Sources: [form and systems map](../../project/project-form-and-systems.md), [development state](../../project/project-state.md).

Automation ideas, including pilot-incapacitation assistance or automatic diversion, require a defined operational use case, crew authority and interface, sensor integrity, failure classification, redundancy and a certification approach. No such function is a confirmed GB2A-P capability. Source: [concept](../../project/project-concept.md).

## Certification position

The latest EASA CS-23 Easy Access Rules checked for this report are **CS Amendment 6 / AMC-GM Issue 5, published 19 May 2026**. CS 23.2005 defines normal-category scope at no more than **19 passenger seats** and **8,618 kg maximum certified takeoff mass**. Certification levels depend on passenger seats: a two-seat layout with one pilot and one passenger would ordinarily be **Level 1**. The high-speed classification is tied to operating limits, including **M_MO greater than Mach 0.6** or **V_NO/V_MO greater than 250 KCAS**, rather than a cruise target alone. GB2A-P's final level and speed classification depend on its actual approved configuration and limits. Source: [EASA current CS-23](https://www.easa.europa.eu/en/document-library/easy-access-rules/online-publications/easy-access-rules-normal-category-CS-6-AMC-GM-5?erules-id=ERULES-1963177438-20355).

EASA describes a type-certification process of technical familiarisation and basis, an accepted certification programme, compliance demonstration, then technical closure and approval. The applicant must address novel features and propose means of compliance for EASA acceptance. For GB2A-P, no authority-agreed certification basis, means-of-compliance matrix, special-condition assessment or compliance evidence exists in the available record. The current CS-23 publication is a starting reference, not an assigned GB2A-P basis or a certificate. Source: [EASA aircraft certification](https://www.easa.europa.eu/en/domains/aircraft-products/aircraft-certification); project status: [development state](../../project/project-state.md).

## Current external benchmark context

Manufacturer figures show the scale of the trade, but their occupant, reserve and speed conditions differ from the undefined GB2A-P design mission. They are **not** project performance data.

| Aircraft | Manufacturer-published figure | Comparison limit |
| --- | --- | --- |
| Embraer Phenom 300EV | Up to **Mach 0.80** and **3,806 km** range with NBAA IFR reserves | Range is substantially below the GB2A-P **7,000–8,000 km** target; cabin, payload and mission assumptions are not matched |
| Dassault Falcon 2000LXS | **7,408 km** at **Mach 0.80**, with **6 passengers**, **2 crew** and NBAA IFR reserves; **19,414 kg** maximum takeoff weight | Its published range overlaps the target, but the aircraft is above the CS-23 **8,618 kg** mass scope and has a different occupancy and design |

Sources: [Embraer Phenom 300EV announcement](https://www.embraer.com/media-center/?detail=27337&mediatype=NEWS), [Dassault Falcon 2000LXS datasheet](https://www.dassault-aviation.com/en/civil/falcon-family/falcon-2000lxs/), [EASA CS 23.2005](https://www.easa.europa.eu/en/document-library/easy-access-rules/online-publications/easy-access-rules-normal-category-CS-6-AMC-GM-5?erules-id=ERULES-1963177438-20355). The comparison indicates a major feasibility question; it does not prove that the GB2A-P target is achievable or unachievable.

## Decisions and evidence needed next

1. **Mission definition:** specify two-person and baggage loading cases, origin and destination airports, route, winds and weather, alternates, reserve policy, cruise schedule and runway requirements. Source: [requirements](../../project/project-requirements.md).
2. **Feasibility loop:** create controlled candidate mass, fuel or energy, drag, installed propulsion and mission models; test the target range and speed together and the **8,618 kg** CS-23 mass threshold. Sources: [baseline](../../project/project-baseline.md), [EASA CS 23.2005](https://www.easa.europa.eu/en/document-library/easy-access-rules/online-publications/easy-access-rules-normal-category-CS-6-AMC-GM-5?erules-id=ERULES-1963177438-20355).
3. **Configuration trade:** compare airframe and power-plant candidates using the same mission and reference assumptions; include cabin use, failure cases, noise, maintenance, integration and certification effort. Source: [form and systems map](../../project/project-form-and-systems.md).
4. **Preliminary design:** develop loads, structures, stability and control, high-lift and low-speed performance, aeroelasticity, systems and safety evidence, then validate aerodynamic and mission models. Sources: [baseline](../../project/project-baseline.md), [aerodynamic methods](../../project/aerodynamic-analysis-methods.md).
5. **Certification programme:** develop the proposed basis and means-of-compliance matrix with EASA, followed by controlled analyses, ground and flight tests, conformity and continued-airworthiness evidence. Source: [EASA aircraft certification](https://www.easa.europa.eu/en/domains/aircraft-products/aircraft-certification).

**Open decision:** the existing record cannot yet support selecting a configuration, committing to a propulsion architecture, stating a GB2A-P range or mass, or making a compliance determination. Each would require the missing project-specific evidence and review described above. Source: [data rules](../../project/project-data-rules.md).

## General development plan

The programme should advance through evidence gates. Dates, budgets and suppliers remain **TODOs** because the current project record does not establish them. The phases below describe the work needed to pursue the stated certified-aircraft objective; passing a phase requires its evidence, not merely completing its activities. Sources: [baseline development gates](../../project/project-baseline.md), [development state](../../project/project-state.md), [EASA aircraft certification](https://www.easa.europa.eu/en/domains/aircraft-products/aircraft-certification).

| Phase | Main work | Completion evidence |
| --- | --- | --- |
| Define the mission | Fix payload, airports, route and reserves; turn comfort and operating intent into measurable requirements. | Reviewed requirements and operating cases. |
| Test feasibility | Close mass, fuel or energy, drag, propulsion and mission models across the target envelope. | Traceable sizing study, sensitivities and a CS-23 mass-scope check. |
| Select a configuration | Compare airframe, propulsion, cabin and systems candidates under the same assumptions. | Recorded trade and selected candidate for preliminary design. |
| Develop preliminary design | Establish geometry, loads, stability, controls, structures, systems and safety architecture. | Integrated models and reviewed preliminary design data. |
| Validate and refine | Correlate analysis with appropriate component, ground and flight tests; resolve performance and safety margins. | Controlled test reports and updated models. |
| Demonstrate compliance | Agree the programme with EASA and complete conformity, compliance and flight-test evidence. | Accepted compliance evidence and type-certification decision. |
| Prepare service entry | Establish production control, maintenance instructions, training and continued-airworthiness processes. | Approved production and support arrangements for operation. |

At each gate, record the configuration and model revisions, assumptions, uncertainty, unresolved risks and the decision to continue or revise. A failed feasibility gate calls for revising a target or concept through the project's change process before detailed design proceeds. Sources: [data rules](../../project/project-data-rules.md), [baseline](../../project/project-baseline.md).
