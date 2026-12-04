# Native hinge timestep refinement — 4 December 2026

The completed `routed-spatial-20261204-f3f458` diagnosis reconciles all 196
instantaneous spatial paths and 98 native power records. Its 12 analytic
controls pass. The maximum rate error against recorded actual motion is
6.512727942966514e-8 m/s against the original 2e-6 m/s bound; maximum power
error is 2.7300921280969355e-6 W against 1e-4 W. Both saved copies and the
four-file review are D:-verified. This supports the spatial arithmetic. It
does not show that Unity's reported velocities match a continuous hinge
trajectory. The original `native-routed-motion-20261204-c63ffb` remains FAILED.

## Question and declared intervention

Does halving the native timestep reduce the observed departure from an ideal
hinge? The isolated full Avatar retains the same geometry, gravity, zero
joint-friction diagnostic setting, joint limits and solver iteration settings.
It retains the same 40 N pulses and total duration. This is a mechanical
diagnosis with prescribed forces, not a physiological motor experiment.

The default diagnostic remains the original eight steps at float32(.005) s.
The explicit `--native-routed-substeps` argument accepts only 1, 2 or 4 and
requires an isolated routed case. Each refined run starts with the same
0.35-radian knee pose, advances one original interval passively, then seven
original loaded intervals. Each loaded interval has N substeps with the same
held tension. All force switches therefore occur at identical physical times.
The live world timestep, biological kernels and standing host are unchanged.

At each refined physical endpoint, the same path observer also measures length,
velocity, joint coordinate, reported joint speed and actual point velocities.
The observer must leave the complete body state and force accumulators intact.
Before/after duplicate observations must agree exactly, apart from the explicit
tension input. Original endpoint, load and sensory records are retained.

## Prospective experiment

Four groups each contain quiet, left, right, both, both-cut, invalid-last and
both-replay cases: original legacy pose, then bent knees at N=1, 2 and 4.
That is 28 native cases, 448 physical steps, 3,920 point forces and 1,568
constraint moments. The original legacy and bent N=1 records must replay the
completed failure's physical states, path/load values and sensory measurements
exactly. Only native process instance identifiers and the explicitly wall-clock
`timestampMs` fields of body/contact records are excluded across processes;
their raw values remain saved. No physical timestamp, sequence or value is
removed. Initial posture, fixture geometry and mechanical settings must match
across N=1/2/4.

All original load checks and bounds are retained. Ideal hinge rate/power failures
are emitted separately, not weakened or relabeled as passing. The unchanged
independent spatial calculation runs at 80/110 digits over 1,372 pre/post-step
paths and 343 power records. It does not use the candidate's rate or power as
reference input. Point-velocity reconstruction remains bounded by 2e-6 m/s.

At 336 matched path endpoints, the analysis reports ideal-hinge residuals,
insertion-velocity closure and transverse angular motion. It retains 644
central-difference observations of actual insertion position, knee coordinate
and path length, explicitly marking force-switch samples. It also compares
all body endpoints at the nine common physical times between N=1/2 and N=2/4.
These are sampled resolution trends, not a proof of continuous trajectory
accuracy. Native float precision and discontinuous acceleration can limit
finite differences. No smoothing or projection onto the ideal hinge is used.

Before Unity, the visible PowerShell window must pass 10 schedule controls,
the solution-manifest regression, six analytic time/replay controls, the
existing 12 independent spatial controls and eight Avatar build-input checks.
The completed 169-case geometry review is preserved and generated Unity
geometry parity is checked. Both .NET author builds and the Unity C#9 source
compile succeeded; these are not executed test results.

## Evidence and interpretation

`routed_refinement_study.py` freezes a clean pushed Git revision, completed
original captures/reviews, licensed Avatar inputs, numerical dependencies and
executable identities. A verified D: copy precedes launch. The window uses its
own Unity project/player, records the actual selected managed runtime and
executed binaries, preserves all captures, and verifies the final D: backup.
No old save, live brain or pending neuronal capture is read.

DIAGNOSTICS_COMPLETE requires successful acquisition, original replay, force
accounting and instantaneous spatial checks. The report separately states
whether the original ideal-hinge bounds pass at the finest step and whether
sampled discrepancies decrease. Neither outcome qualifies native kinematic
consistency, independent coupled accuracy, anatomical calibration, neuronal
authority or standing. Preserve c63ffb's FAILED status regardless.

The recurrent brainstem/motor window `2dd271` remains pending and uninspected.
All new test/model execution belongs to a visible independent PowerShell window;
wait for Paul's final footer before reviewing results. Goal active/incomplete.

## Launch checkpoint

Frozen revision `ee8c0a0` was pushed. Working and frozen data-only preflights
passed, and both initial 2,736-file copies plus their manifest were verified.
The independent visible task `DNNE-Routed-Refinement-a55541d4d961` was started
for `D:/DNNE-build-work/routed-refinement-20261204-f7e53f`.

Exactly two reports are now pending: this `f7e53f` comparison and recurrent
brainstem/motor `2dd271`. No postlaunch process, status, log or result has been
inspected for either. Wait for Paul's final completion/failure footers before
reviewing. The launch is not a test pass. Goal remains active and incomplete.
