# Can the loaded vestibular cable generate a remote electrical event?

[Impact replay](DNNE_Loaded_Vestibular_Replay_2026-12-14.md) moved the sensory voltage without emitting any events. Before adjusting transduction, test whether a known electrical input can evoke a remote crossing. Keep the original loaded hair cell, cleft, calyx, cable geometry, all starting gates and concentrations, nonlinear settings, observed node and 0 mV crossing rule. Do not feed the experiment to DNNE.

## Isolated current control

The [internal test constructor](../src/NRE.SimAvatar/AvatarVestibularAfferentDynamics.cs) adds one immutable current schedule to an existing cable compartment. It adds the inward current divided by that compartment's capacitance to both implicit stage derivatives. A separate integral records charge in fC, included in the existing cable charge residual. The diagnostic fingerprint includes the drive. No existing public constructor, ordinary ledger shape, endogenous current or learning operation changes. The [observer](../src/NRE.SimAvatar/AvatarAfferentEventObserver.cs) rejects observation at the driven site.

Only the [isolated probe](../tools/NativeMotorBridgeProbe/AfferentCurrentStudy.cs) and its tests use this input. A zero-displacement baseline precedes a current pulse at heminode-000. Observe node2-000. For each of 0, 100, 400 and 1,600 pA compare the original cable with the same initial state and its axonal sodium conductances set to zero. The blocked variant is an intervention from the original state. The zero-current blocked case records its own drift. These are computational challenges without a claim to measured human inputs.

Take 5,120 steps at the saved drop reference interval and 10,240 at half that interval. The pulse occupies the half-open range [512,1536) in the first grid and [1024,3072) in the second. This gives approximately 0.3125 ms before the pulse, 0.625 ms of current and 2.1875 ms of free response. The complete comparison has 122,880 steps. Every condition has its own identity. Store voltages at every cable compartment, observed brackets, emitted events, integrated input, initial and final states and any failed prefix.

## Decision

[Analysis](../tools/afferent_current_study.py) checks all 134 controls, saved state identity, node and clock ownership, remote brackets, event residuals, the original four ledger bounds and commanded charge within 1e-9 fC. Report a selective crossing only when both grids have equal positive event counts with axonal sodium enabled, both blocked counterparts are silent, and both zero-current controls on both grids are silent. Preserve the raw outcome even without selectivity. A crossing in both variants could reflect passive spread. Inspect waveforms before attributing it to regeneration.

This control does not establish natural sensory discharge, full action-potential propagation, independent trajectory accuracy, anatomical calibration, brainstem activity, posture or recovery.

## Launch

Revision `76d28de807f8cfff1c74adb7d2c79fe91fa41cb6` is pushed. Both Release builds compiled cleanly. The metadata inventory counted 134 cases across 101 test methods. Initial D drive backup verified 2,498 files plus manifest. Started independent visible PowerShell task `DNNE-Vestibular-Convergence-d29b1381a3f5` for `afferent-current-20261214-59dd02`. Wait for the operator's completion report before reading any output. Check both copies, source, binaries, all conditions and current-analysis.json before interpreting the crossings.

## Reviewed result

Paul reported completion of `59dd02`. The [review](../tools/review-current-and-placement-20261214.py) verified both 3,140-file copies, the original code and runtime, 134 tests, and all 122,880 sample rows. Review manifest SHA-256 `E55EC8317612CD55361C31E740C05EE9BB216D0FAC6AE6E7924286FE256CF056`. No packets or commands left the isolated preparation.

| Pulse (pA) | Peak at node 2 (mV) | Peak with axonal sodium blocked (mV) | Upward crossings per run, normal / blocked |
| ---: | ---: | ---: | ---: |
| 0 | −63.70 | −63.70 | 0 / 0 |
| 100 | +28.55 | −55.38 | 1 / 0 |
| 400 | +29.33 | −29.79 | 1 / 0 |
| 1,600 | +57.86 | +49.95 | 1 / 1 |

Both time steps agree on the counts. At 100 pA the remote crossing occurred 1.5993 ms from the start, after the 0.9375 ms pulse end. At 400 pA it occurred at 0.8521 ms. Both depended on axonal sodium conductance in this comparison. A crossing alone is ambiguous at 1,600 pA. A direct current can evoke a remote event with the original gates and observer. Natural head motion has yet to do so in the saved loaded replay. Next examine delivery from the hair cell and calyx to the nerve, including the missing synaptic release path. Keep the observer unchanged and electrode out of the live body.
