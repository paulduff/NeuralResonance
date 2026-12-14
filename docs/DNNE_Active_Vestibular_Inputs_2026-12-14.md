# Active vestibular inputs, 14 December 2026

## Why test support separately?

In the earlier embedded reference `NativeActiveCanalSource.json`, the right head point has vertical velocity about -0.04904 m/s at the first 5 ms endpoint. The measured gravity there is about -9.81 m/s². A point accelerating near gravity gives a small gravity-minus-acceleration reading even with an upright skull. The first endpoint alone cannot explain a full capture. Use both raw velocities and the head orientation at each step. A quiet canal trace by itself says little about linear acceleration.

## Isolated implementation at 1c5c5a2

- `NativeActiveCanalSource` uses a shared constructor for the retained hair cell, cleft, calyx, cable, loaded chemical state, nonlinear solver, observation node and voltage threshold. Each additional receptor has a distinct cell, cable, event source and progression through time. Reusing the loaded membrane model for otoliths is a controlled assumption. Otolith-specific physiological tuning remains open.
- `NativeActiveVestibularInputs` binds the original two right canal cells and any explicitly selected gravity-sensitive cells to the same measured baseline and passive endpoint. It checks material-point receipts and clocks. Reusing the original contact delay, input weight and release parameters gives a wiring comparison. There is no inferred anatomical targeting.
- The original `--native-active-feedback` mode remains canal-only. A separate `--native-active-mixed-feedback` mode requires protocol version `native-active-mixed-vestibular-feedback-v1` and `otoliths.json`. The selection requires provenance, the physical ear, unique source and hair cell identities, explicit projection vector and offset, and receiving cell indices. No automatic gain or rate conversion is supplied. The existing world owner initializes paused, and only the isolated experiment explicitly resumes its declared intervals.
- No change to live DNNE, Avatar equations, Unity geometry, the editor, old saves or learning. The original mixed delivery study and full review are in `DNNE_Mixed_Feedback_2026-12-14.md`.

## Two independent reports pending

| Window | Pushed source | Initial verified D drive copy | Scope |
| --- | --- | ---: | --- |
| `native-feedback-signal-20261214-15951b` | `12c1f8b` | 2,438 files plus manifest | Read the original 393,216 canal samples, compare voltage endpoints to their original thresholds and retain both resolutions. |
| `active-vestibular-20261214-8f9390` | `1c5c5a2` | 2,441 files plus manifest | 18 active component controls and 275 regression cases. The head motion is prescribed. No native player or live brain is run. |

Do not inspect a pending run. Wait for Paul to report each final footer. Source and test assemblies built without warnings before the second launch. This records launch receipts only.

The active component suite covers an upright supported head, freely falling head, static ±30 degree roll and lateral acceleration. A unit projection of 1 nm per m/s² on a declared axis is diagnostic. Each 0.125 ms control compares 256 accepted steps with direct evolution at the exact same displacement, and retains a separate zero-displacement control. Inspect signed input, transduction charge, voltages and events separately. A four-source protocol peer also checks an acknowledged body interval with two active right-canal cells and one oppositely oriented horizontal projection per ear. Its two motor cells are a small connectivity control. It is not the 294-cell Unity experiment.

## Decision after review

Verify both copies, frozen sources, executed binaries where applicable, declared runtime, exact case inventory and saved numerical records. For `15951b` require the signal-specific status and preservation checks. For `8f9390` require the five physical records and four original fibre states plus the retained regression evidence. Treat diagnostic completion separately from firing.

If both support an active comparison, first reuse the completed native head endpoints at both original resolutions. Preserve the original canal signals for matched comparison and declare all otolith directions, offsets, contacts and assumptions before launching. Keep the saved motion replay separate from a causal new Unity trial. Check the material-point acceleration, time spent supported, signed mechanical displacement, charge, observer voltage, source spikes, actual receptor arrivals and postsynaptic voltage. Never tune a threshold solely to produce a spike. The original eight-interval, two-tibialis-anterior study does not test standing or recovery.

## Reviewed after the operator reported 8f9390 complete

Both 3,043-file copies and 2,435 frozen source files verified. The five-file review and its D drive copy are named `active-vestibular-20261214-8f9390-review`. Reproducing the saved accounting gave the same analysis. All 293 cases passed. No active control crossed the original 0 mV observer threshold in 256 steps over 0.125 ms.

| Prescribed motion | Observed axon end minus start in mV |
| --- | ---: |
| Upright, supported | +0.02069582 |
| Free fall | effectively zero |
| Positive roll | −0.00973377 |
| Negative roll | +0.01014474 |
| Lateral translation | −0.00401872 |

The projected input, charge and signed electrical response are measurable. These brief controls use a declared projection and a shared reference cell model. They do not establish firing physiology, equilibrium under sustained loading or motor control.

The completed 260ae9 head receipts add an important boundary condition. At steps 0 through 9 both feet report zero force at both resolutions. The left ear's downward gravito-inertial component is within 0.011 m/s² of zero at every derived endpoint. The visible foot boxes start above the floor. The original 40 ms feedback interval samples a drop before weight bearing. Preserve that as a free-motion control. Capture unforced motion through first load and unloading before interpreting silence as a defect in a neural pathway. A passive impact by itself cannot establish standing.
