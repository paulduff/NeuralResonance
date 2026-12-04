# Moving routed loads: preserved failure and spatial diagnosis

## Completed native comparison

Paul reported the final FAILED footer for
`D:/DNNE-build-work/native-routed-motion-20261204-c63ffb`.
Both complete 3,200-file inventories, frozen Git source and all 144 player
files were verified. Eight asset controls and the separate Unity build passed.
All fourteen native cases exited successfully; analysis failed on the bent
posture. The original seven cases reproduce `77c932` exactly, including body
states, source path values, native point/moment commands and powers.

Frozen revision: `cce4df37808a2905e269b320c5e62598092178ff`.
The six-file review at `artifacts/native-routed-motion-20261204-c63ffb-review`
has a verified matching copy under `D:/DNNE-desktop-runs/UnityWorld/`.
The review reproduced both 26,215-check analyses without running a model/test.
The original combined `analysis.json` is absent because the first failed
per-pose analysis stopped it; the review does not add one to the old package.

Exactly 114 bent-posture checks failed: 98 ideal-hinge length-rate checks and
16 ideal-hinge power checks. Other checked quantities, including length,
generalized load, force/moment accumulation and reset, passed. Cut/quiet,
invalid/quiet and repeated/driven control states remain exactly equal. All
fourteen cases used identical mechanical settings; only the two initial knee
positions changed in the bent fixtures. Every recorded bent knee remains clear
of its stops, and both initial poses are established as declared.

The final driven knee angles relative to each same-pose quiet condition are
-0.004643172025680542 rad (left), -0.004964232444763184 rad (right), and
-0.005442976951599121 / -0.005998760461807251 rad (both left/right). These
are about 0.27–0.34 degrees less bending. Every driven final angle is still
greater than its initial 0.35f radians: this is reduced bending, not absolute
straightening or standing. Largest recorded active power is about 1.91 W.

## Diagnosis and unresolved question

The old analytic reference assumes exact one-coordinate hinge kinematics:
length rate = 0.042 times relative angular speed and power = minus tension
times that rate. Recorded insertion velocities do not exactly satisfy that
ideal hinge identity. A read-only calculation on sixteen saved paths found
that their projection along the distal path accounts for nearly all of the
length-rate discrepancy. For example, the first quiet right-knee record has
an ideal-rate discrepancy -0.00011567284392839747 m/s and a projected insertion
velocity residual -0.00011567100265372722 m/s. The matching pivot positions
are much closer than their velocities. This is evidence for a kinematic
assumption/sampling issue, not proof of its specific native-engine cause.

The exploratory calculation is retained with this checkpoint as
`artifacts/routed-spatial-exploration-20261204/inspect-routed-motion-kinematics.py`.
No source, original bound, observed body state or original status is repaired
by that calculation. Native pose/velocity timing, hinge closure and finite-time
trajectory accuracy remain unresolved. Do not project or replace the actual
body velocities merely to make the ideal identity hold.

## Next independent window

The authored saved-spatial study evaluates all 196 path records and 98 power
records, from both postures and all seven cases. Twelve analytic controls run
first: curved length; positive/negative/zero coordinate rate; rigid translation;
rigid rotation; combined frame/coordinate motion; uniform scaling; helical axial
separation; a clear straight segment; distal stretch; invalid inside endpoint.

The reference reconstructs physical point velocities from the original saved
body linear/angular velocities and centers. Virtual patellar velocity follows
the declared constraint Jacobian and relative angular rate. It checks these
reconstructions against the retained point velocities. It then differentiates
the entire spatial route (two tangents, helical cylinder arc, distal straight
segment) at 80 and 110 digits, using mpmath 1.3.0 with its preserved wheel and
pure Python backend. Affine point/frame perturbations define an instantaneous
derivative only; they are not a simulated finite-time trajectory.

Both reference precisions receive the same explicitly rounded binary64 inputs;
those inputs and all reference outputs are saved. The reference does not use
the candidate path velocity or observed power to calculate its expected rate.
The original geometric/velocity/power limits remain 2e-6 m, 2e-6 m/s and
1e-4 W. Independent precision agreement is 1e-60. Other original native load
checks remain retained in the unchanged failed study and its full review.

This is a different, explicitly named proposition: instantaneous spatial
accounting for the observed motion. The new report must continue to state
`originalMotionStudyStatus = FAILED`, `originalIdealHingeCriteriaPassed = false`,
`nativeKinematicClosureQualified = false`, `movingLoadStudyRequalified = false`.
A pass cannot replace the failed ideal-hinge criterion or qualify coupled
trajectories, anatomy, neuronal authority or standing. A subsequent native
sampling/step-refinement investigation is still needed to resolve the velocity
closure mismatch. No Unity/body, muscle, neuron or saved brain is rerun here.

All earlier body, biological, fixture and test source is byte-identical in the
original and new Git archives. The original 3,200-file working/protected copies
are verified before and after the study. A separate final D: backup preserves
this diagnosis. Execution belongs to a visible independent PowerShell window;
no live monitoring. At authoring, zero experiments are pending.

## Independent anatomy work held

Before this result arrived, read-only source review confirmed that the pinned
Rajagopal knee includes secondary rotations/translations and nontrivial joint
frame orientations. Source quadriceps routes use a single cylinder and range
`-1 -1`; a permanent guessed span is not justified by that declaration. The
pinned OpenSim `GeometryPath.cpp` searches active adjacent spans in the declared
range and prioritizes an intersecting mandatory wrap. For quadrant `all`,
`WrapCylinder.cpp` distinguishes intersection from a no-wrap segment. The next
anatomy step must retain that routing choice and the explicit simplified native
knee reduction. No anatomy or native model edit was made during this review.

Sources, same previously pinned core revision:

- https://github.com/opensim-org/opensim-core/blob/c00135abd92d4d7ac155d1e604dfa1612493ea3c/OpenSim/Simulation/Model/GeometryPath.cpp
- https://github.com/opensim-org/opensim-core/blob/c00135abd92d4d7ac155d1e604dfa1612493ea3c/OpenSim/Simulation/Wrap/WrapCylinder.cpp
- https://github.com/opensim-org/opensim-core/blob/c00135abd92d4d7ac155d1e604dfa1612493ea3c/OpenSim/Simulation/Wrap/PathWrap.cpp

## Launched

Frozen pushed revision: `b1fb205`.
Results: `D:/DNNE-build-work/routed-spatial-20261204-f3f458`.
Protected copy: `D:/DNNE-desktop-runs/UnityWorld/routed-spatial-20261204-f3f458`.
Independent visible task: `DNNE-Routed-Spatial-6ee3b5d60de0`.

Both working and frozen data-only preflights passed; the initial backup has
2,706 verified files plus manifest. Exactly ONE report is pending (`f3f458`).
No postlaunch process, status, logs or outputs have been inspected. Wait for
Paul's final footer; do not rerun or infer completion. The earlier native
`c63ffb` remains FAILED and preserved. Goal active/incomplete.

## Completed spatial review

Paul reported the final `DIAGNOSTICS_COMPLETE` footer for `f3f458` on 4 December.
Both 2,715-file copies and 2,334 Git files verified, together with the original
failed moving-knee study and its two 3,200-file copies. All 12 analytic controls,
196 spatial paths and 98 power records passed; both saved arithmetic products
reproduce exactly. The four-file review is D:-verified at
`artifacts/routed-spatial-20261204-f3f458-review`.

Maximum rate error is 6.512727942966514e-8 m/s (bound 2e-6); maximum power error
is 2.7300921280969355e-6 W (bound 1e-4). Accounting for the recorded insertion
velocity departure from an ideal hinge leaves at most 6.512727939800636e-8 m/s
of the original mismatch. This supports the instantaneous spatial arithmetic.
Native hinge kinematic consistency and finite-time convergence remain open;
`c63ffb` remains FAILED with all original bounds. No model/test was rerun for
the result review. The parallel integration work is recorded in
`DNNE_Recurrent_Motor_Branch_2026-12-04.md`.
