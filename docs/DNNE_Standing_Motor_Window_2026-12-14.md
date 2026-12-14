# Reading the last ten seconds of supported standing

The [original Unity observer](Unity_Standing_Observation_2026-10-12.md) accumulated motor ticks and leg activity over the whole trial. Activity before a fall could therefore qualify ten subsequent seconds of passive support. Its recovery measurement discarded evidence at a support interruption, but retained old commands throughout a long uninterrupted stance. In addition, the legacy leg activity flag included requested joint stiffness.

## Revised measurement

The report identifies the rule as `standing-supported-motor-window-v1`. The per-step trace is `standing-trace-v3`. The physical bounds, support detection, independent whole-trial joint limit and integration requirements are retained. No code here chooses a stance, drives a joint or feeds a balance correction to the brain.

- Count a motor tick when an authorized command advances beyond the highest tick observed in this trial. A command already seen while falling cannot become a new observation on return to support.
- Keep the timestamps of the two most recent advances under uninterrupted support. Both must fall within the last ten simulated seconds. A command belongs to the beginning of its physical step. The left boundary is inclusive.
- In that interval require an authorized command that requests lower-body activity and a leg torque above the existing 0.00001 threshold while that command is applied. A delayed response to a held command retains the tick's original time. Repeated application cannot refresh it. Arm-only activity and a stiffness setting without torque cannot qualify.
- The torque reading is the largest sum of absolute torques on any one leg joint's active axes, in N m, after clamping and writing the joint force. It is a command-side measurement. It cannot establish a muscle's contribution to subsequent motion. The observer does not require leg commands continuously for ten seconds.
- A support break clears the three timestamps. Nonfinite measurements invalidate the trial. Recovery history remains separate from support at the end. A past limit strike still excludes whole-trial standing and permits a later local recovery.

The report includes `legacyStandingCriterionMet`, `standingCriterionMet`, `finalSupportedMotorWindow`, `recoveryObserved` and `recoveryCriterionMet`. The first field allows comparison with historical runs. The supported window is a component measurement. Final standing and recovery also require completed integration. The launcher identifies old reports without retroactively assigning them the new criterion.

This observer belongs to the legacy population-command player. It cannot establish direct motor-axon control, a corrective reflex or learning. The [separate plantar studies](DNNE_Measured_Muscle_Start_2026-12-14.md) deliberately retain the original player and test sources at `6beb649` for the drop and `e9e6dd0` for the floor experiment. Their 85 ms physical horizon cannot qualify a ten-second stand.

## Controls

Use the repository Python environment with `-I -B tools/native_plantar_study.py prepare-standing-controls`. Verify the new D drive backup before invoking the package's frozen `start-plantar-point-window.ps1` with `-PackageDirectory`. Wait for the operator to report the independent PowerShell window's final footer. Require 12 balance observation cases, nine earlier standing cases and [14 new controls](../tests/NeuralResonanceEngine.DNNE.Tests/UnityStandingWindowTests.cs) across 27 methods. They cover the counterexamples, time boundaries, replay, delayed torque, interrupted support and invalid readings. Neither these fixtures nor direct compilation of the Unity scripts exercises an actual player.
