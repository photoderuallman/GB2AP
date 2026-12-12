# Aerodynamic analysis methods for GB2A-P

Purpose: connect the project questions to AVL and SU2 while preserving the limits of each method. This is a method plan, not an aerodynamic result or a fixed software configuration.

## AVL: rapid lifting-surface analysis

[Budziak's AVL study](../sources/03-aerodynamics/avl-budziak-analysis-2015.pdf) is a practical introduction to modeling wings in Athena Vortex Lattice and comparing induced-drag trends. The local [AVL User Primer](../sources/03-aerodynamics/avl-user-primer.pdf) is the primary reference for model inputs, reference dimensions, trim, stability derivatives and method limits. Use AVL for early wing/tail arrangement, lift distribution, induced-drag trends, control-effectiveness and stability/trim questions where its thin-surface, small-disturbance assumptions are reasonable.

AVL is an inviscid vortex-lattice method with a subsonic Prandtl–Glauert compressibility treatment. The primer marks that treatment unreliable around Mach 0.8 for an unswept wing and notes that wing-normal Mach matters for swept wings. For GB2A-P's target cruise, AVL alone cannot establish shock location, wave drag, boundary-layer separation, buffet, total drag or cruise range. Its induced drag is only one part of a complete drag build-up; avoid interpreting a wing-only efficiency factor as the aircraft's full drag polar.

## SU2: higher-fidelity compressible analysis

The user-provided [Palacios et al. SU2 paper](../sources/03-aerodynamics/su2-palacios-large-scale-design-2015.pdf) demonstrates RANS-based transonic aircraft shape design with a continuous adjoint on the NASA Common Research Model. It is an optimization research case, not a general RANS textbook or a validated model for GB2A-P. SU2 can support compressible-flow studies of candidate airfoils, wings and later integrated geometry, including pressure, shock and viscous effects represented by the chosen equations and turbulence model. The offline [SU2 external-aerodynamics setup guide](../sources/03-aerodynamics/su2-rans-setup.txt) and [turbulence-model documentation](../sources/03-aerodynamics/su2-turbulence-models.txt) are dated snapshots of living software references; pin the actual SU2 release and case configuration before relying on output.

## Analysis handoff

1. Define the question, flight condition, candidate geometry and required output. Keep reference area, span, chord, moment center, axes and units consistent across tools.
2. Use AVL for inexpensive arrangement and sensitivity studies within its validity range. Record which effects it omits.
3. Use SU2 for selected transonic candidates and conditions, with mesh and far-field studies, residual and force convergence checks, turbulence-model sensitivity and comparison with published validation cases or test data.
4. Reconcile SU2 and AVL for quantities they both model, but explain differences by physics and reference definitions. Integrate the validated aerodynamic data with mass, propulsion and mission models.
5. Escalate buffet, high-lift separation, icing and aeroelastic questions to methods and tests suited to those phenomena. A steady RANS result does not by itself settle them.

All numerical outputs belong in controlled analysis records under [project-data-rules.md](project-data-rules.md). Example values and geometries in the two papers are **not** GB2A-P design data.
