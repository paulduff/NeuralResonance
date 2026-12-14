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
