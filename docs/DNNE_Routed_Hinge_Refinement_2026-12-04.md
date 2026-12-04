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

## Completed refinement review

Paul reported `f7e53f` complete. Both 4,976-file copies and 2,349 Git files
were verified. All 13 saved analysis outputs reproduced exactly without a
new physics or neuronal run. Eleven managed, 18 analytic and eight asset
controls passed. All 28 native cases completed: 448 steps, 3,920 point forces
and 1,568 constraint moments. Both original poses replay exactly, and all
1,372 spatial paths / 343 power checks pass. The six-file review is D:-verified.

At common physical times, maximum ideal-hinge rate error fell from
1.1567284392839747e-4 to 2.665976533322567e-5 to 5.807595486712058e-6 m/s
for subdivisions 1, 2 and 4: a 19.9175-fold reduction overall. RMS error fell
18.0816-fold. Maximum neighboring-resolution position differences fell from
0.495824 mm to 0.247770 mm. This demonstrates timestep sensitivity. The
finest run still fails the original 2e-6 m/s rate and 1e-4 W ideal power limits;
its largest pre-step power discrepancy is 3.6105347356274464e-4 W.

Central-difference consistency also improves but remains unresolved. The
largest finest-step coordinate-rate discrepancy is 0.0231000 rad/s; position
and velocity have native float precision and force switches are retained.
A useful convergence trend is not independent coupled trajectory accuracy.
The original c63ffb failure remains FAILED and standing remains unqualified.

## Prospective finer comparison

The explicit `prepare --finer` mode freezes only N=4, 8 and 16: 21 cases,
1,568 physical steps, 13,720 point forces and 5,488 constraint moments. It
replays all seven completed N=4 cases exactly against preserved f7e53f records,
including the after-step paths. It then halves the step twice more without
changing pulse times, duration, geometry, mechanics or any numerical bound.
The independent calculation covers 5,488 spatial paths and 1,372 powers;
336 common-time paths and 2,702 finite-difference rows remain explicit.

Only the diagnostic schedule gains N=8/16. Its rejection control now rejects
N=32; both new settings are checked at every old force boundary. The visible
window requires 13 managed cases (12 schedule plus the manifest), the same
18 analytic controls and eight asset checks, followed by its separate Unity
build and capture. No source from either completed study is overwritten.
Success must still report the original finest ideal bounds separately from
successful acquisition and accounting. No live standing policy is changed.

## Finer launch checkpoint

The .NET author build passed with zero warnings/errors; the Unity C#9 source
compile passed with zero errors and seven existing deserialization warnings.
Syntax, exact 13-case inventory, metadata and the fixed matrix were checked.
No tests or models ran during authoring.

Pushed revision `780e6c8` is frozen in
`D:/DNNE-build-work/routed-finer-20261204-9daba5`. Working and frozen data-only
preflights passed; the initial 3,388-file D: copies plus manifest were verified.
Task `DNNE-Routed-Refinement-8765305da5d0` was started independently in a visible
PowerShell window. Exactly one report is pending: `9daba5`. No postlaunch
process, status, log or output was inspected. Wait for Paul's final footer.

Both preceding windows are fully reviewed. The next independent neuronal
integration should use `ReticulospinalCircuit.Motor`, its original axon lanes
and `AvatarCausalMotorPlant` with actual body receipts. The existing driven
two-cell fixture has no attached muscle output; the body barrier control is
quiet. Two reference motor cells must not silently become a complete 147-unit
muscle population or substitute a firing-rate command. `NativeArticulatedBody`
already supplies acknowledged full-body geometry and a passive initial
attachment; its original head samples can feed the sensory owners later.
The complete neuronal/sensory/native standing loop remains unfinished.

## Completed finer result

Paul reported 9daba5 complete. Both 8,678-file copies and 2,352 frozen Git
files were verified; eleven saved analysis outputs reproduce exactly without
new physics or neuronal execution. Thirteen managed, eighteen analytic and
eight asset controls passed. The 21 native cases contain 1,568 physical steps,
13,720 point forces and 5,488 constraint moments. All 5,488 spatial paths and
1,372 power checks pass, and the earlier N=4 capture replays exactly.

N=8 passes all original instantaneous ideal-hinge checks. N=16 has one failure:
the right-driven case, step 59, left-analytic-knee rate error is
2.063054889082927e-6 m/s against the unchanged 2e-6 limit. The maximum powers
are 8.464258969209659e-5 W (N=8) and 5.706995079535204e-5 W (N=16), both below
the unchanged 1e-4 W bound. N=4 retains 330 failures. Force accounting passes
at every resolution.

At common times RMS ideal rate error decreases from 3.4755120303961508e-6 to
8.107827217932095e-7 to 2.911621248362208e-7 m/s. The maximum does not decrease
monotonically. Neighboring-resolution maximum position difference increases
from 0.143635 mm to 0.246242 mm, both on the left foot in the right-driven
case at interval 8. Maximum joint difference increases from 0.000754423 to
0.002284482 radians. These observations do not establish trajectory convergence
or justify selecting whichever resolution happens to pass. No automatic N=32
run or relaxed limit is selected. Native hinge consistency and independent
coupled accuracy remain unqualified; original c63ffb remains FAILED.

Review: artifacts/routed-finer-20261204-9daba5-review (six files); corresponding
D: backup is preserved separately. No experiment reports remain pending.
The next independent work joins actual recurrent motor output to Avatar's
existing axon, muscle and body owners, with explicit source and body receipts.
This is a causal integration step, not a standing controller or physiological
recruitment claim. The standing intention belongs in DNNE; Avatar executes
motor output and returns sensation. Current prescribed-input fixtures do not
provide an active standing intention or close that sensory feedback loop.
