# Native routed loads and bent-knee motion — 4 December 2026

## Completed result

Paul reported the final footer for `native-routed-path-20261204-77c932`.
Unity built and ran all seven cases at revision
`256d7b43154b2129ba1b18fc58a9d2b64d02c92d`. The earlier `daad83` licence failure
and its evidence remain intact.

Both complete 2,829-file inventories and frozen Git identities were verified.
Eight asset controls passed; all 144 player files were preserved. Recomputing
the frozen saved-data analysis reproduced all 26,215 checks exactly, with zero
failures and maximum error/allowance ratio 0.10372842168537844. The seven cases
account for 56 physical steps, 490 point forces and 196 paired constraint
moments. Original quiet motion, cut/quiet, invalid/quiet and replay/driven
physical-state comparisons were exact. Process-specific instance IDs are
excluded from cross-process identity comparisons only.

Completed evidence: `D:/DNNE-build-work/native-routed-path-20261204-77c932`.
Full protected copy: `D:/DNNE-desktop-runs/UnityWorld/native-routed-path-20261204-77c932`.
The five-file review at `artifacts/native-routed-path-20261204-77c932-review`
has a matching D: backup under `D:/DNNE-desktop-runs/UnityWorld/`.
The review executed no model, native player or test. Its initial reviewer-only
count assertion was corrected from 32 to the actual 24 active knee records;
the original capture, analysis and numerical bounds were never modified.

## Why this did not demonstrate useful motion

Both knees began at their straight lower limits (0 degrees; upper 140 degrees).
Across the saved load records the largest absolute knee angle was
6.533123375618288e-9 radians. Each active 40 N input produced the expected
-1.68 Nm generalized load: extension into the lower stop. The largest
whole-body joint change relative to quiet was 3.259628655882807e-8 radians.
Correct native load transfer has been demonstrated; useful movement has not.

## Prospective comparison

The next independent window will build a separate Unity player and run all
seven conditions twice: original initial posture, then knees bent 0.35 radians
(about 20 degrees). Conditions remain quiet, left, right, both, both-cut,
invalid-last and both-replay. This means 14 cases, 112 physical steps,
980 point forces and 392 constraint moments.

The existing Avatar `SetCalibrationPose` is permitted only at physical step 0,
before direct muscle ownership, in the fresh paused isolated fixture. Both
knees must have the expected single native degree of freedom and the new pose
must be strictly inside their existing limits. All 15 joint states and the
root pose are recorded before/after; only knee positions may change. The
original-posture branch uses no pose setter or transform synchronization.
No reset is permitted once direct muscle ownership begins.

The original seven cases must reproduce the completed `77c932` body states,
path values, applied loads and powers exactly. Both postures use identical
mechanical settings, original geometry, 40 N pulse schedule and 0.005f-second
physics step. Existing diagnostic zero joint friction is retained in both;
it is not a live or anatomically calibrated setting. Old saves and the live
brain are not involved. The existing biological kernels remain unchanged.

All original load tolerances remain fixed: force 2e-4 N, moment 2e-5 Nm,
relative accumulator error 2e-5, length and length-rate 2e-6 in SI units,
generalized load 1e-4 Nm and power 1e-4 W. Cut/quiet, invalid/quiet and
replay/driven state comparisons must also remain exact within each posture.

Additional criteria fixed before launch:

- Recorded initialization equals float32(0.35) radians for both knees.
- After the first passive interval, both knees remain within 0.05 radians
  of that starting angle; every measured knee thereafter stays more than
  0.05 radians from either existing stop.
- Left, right and both driven conditions each show final extension exceeding
  1e-6 radians relative to their own bent quiet condition in each driven knee.
- Each driven condition shows absolute native active boundary power exceeding
  1e-6 W. This is instantaneous power detection, not integrated work or an
  independent coupled trajectory solution.

These are movement detection thresholds, not a useful strength, range,
anatomical fit or standing qualification. The analytic curved-knee fixture is
not a calibrated quadriceps mapping. Actual source anatomical mapping,
independent coupled accuracy and original neuronal control remain outstanding.

## Preparation status

C# source compilation against installed Unity references succeeded with zero
errors (seven existing deserialization warnings). Python and PowerShell syntax
were checked. No new test or native player ran during authoring. Freeze clean
pushed source, check working/frozen data-only preflights, verify the initial
D: backup, then launch the frozen PowerShell window. No live monitoring; inspect
only after Paul's final footer. At this checkpoint zero experiments are pending.
The goal remains active and incomplete.

## Launched

Frozen pushed revision: `cce4df3`.
Results: `D:/DNNE-build-work/native-routed-motion-20261204-c63ffb`.
Backup: `D:/DNNE-desktop-runs/UnityWorld/native-routed-motion-20261204-c63ffb`.
Independent visible task: `DNNE-Native-Routed-76003fa62c7a`.

Working and frozen data-only preflights passed. The initial D: copies contain
2,536 verified files plus manifest. The independent window performs eight
asset controls, a separate Unity build, all fourteen native cases and their
saved-data analysis, then preserves the final D: backup and remains open.

Exactly ONE report is now pending (`c63ffb`); the earlier zero-pending authoring
status is superseded. No postlaunch process, status, log or result has been
inspected. Wait for Paul's final footer before reviewing. Launch is not an
outcome. The goal remains active and incomplete.

## Completed: preserved analysis failure

Paul reported the final FAILED footer. All fourteen native cases completed;
the bent posture failed 98 ideal length-rate and 16 ideal power checks.
See [the complete review and next diagnosis](DNNE_Routed_Spatial_Diagnosis_2026-12-04.md).
This supersedes the pending launch above; the original failure is retained.
