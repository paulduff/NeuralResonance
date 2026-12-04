# Standing intention and gravity feedback: source audit

Source inspected at `c56e2e398557d862226ed1bd12912ec9a386a6c3` on 4 December
2026. This is a static integration review, not a new experiment or a result
from either pending window. No model, test, comparison or benchmark ran.

The existing code contains both postural action selection and gravity-sensitive
input. The present detailed neuronal/native-body experiment connects a narrower
path. Increasing its duration alone would not connect the missing mechanisms.

## What exists and what the current experiment selects

| Function | Existing implementation | Selected by `NativeActiveFeedbackStudy` |
|---|---|---|
| Postural action | `ControlProgram/NeuronalActionSelection.cs` declares stand channel 16; `NeuronalMotorControl.cs` combines a selected posture lane with the righting summary. | No action-selection owner or explicit stand-intention input. |
| Older posture delivery | `AvatarNeuronalMotorBridge.AppendPostureEvents` derives a count of dispatch records from `StandDrive`; `AvatarNervousSystem` and `AvatarArticulatedBody` consume posture drives. | Not selected. These generated population records are not the original discharges of the detailed motor cells. |
| Physical gravity measurement | `AvatarSkullKinematics.Consume` derives interval-average point acceleration from consecutive original head samples, subtracts it from measured world gravity, and projects the result into the head basis. | Native head observations are retained, but the selected canal input uses angular mechanics. Saving gravity in the observation does not connect an otolith receptor. |
| Reduced otolith mechanics | `AvatarClockedVestibularMechanics` retains a three-component otolith state with an explicit initial condition and an 80 ms relaxation time. `AvatarVestibularBundleProjection` can project that state to bundle displacement using declared dimensional coefficients. | Not selected. The projection deliberately has no default physiological gain. |
| Older vestibular ingress | `VestibularLabyrinthTransducer` includes utricular/saccular and tilt populations. `PhysicalBodyTransducerRuntime` turns frame activations into messages. | Not selected. Its source comment explicitly distinguishes generated messages from recorded membrane action potentials. |
| Active sensory input | `NativeActiveCanalSource` constructs the retained canal, cupula, hair-cell/cleft and afferent model at the body clock. | Two distinct reference-cell identities at the same right-canal attachment; not bilateral anatomical calibration. |
| Descending neurons | `ReticulospinalCircuit` owns vestibular-to-reticular/spinal delivery and recurrent reticular/spinal transfer, with an optional detailed motor branch. | Selected, with the declared reticular output map and 294 detailed motor cells. This does not by itself introduce a postural goal. |
| Muscles | Existing `AvatarArticulatedBody` contains hip, knee, ankle, trunk and arm groups. New named-path work separately preserves anatomical attachment provenance. | Only the two complete tibialis anterior paths and their slow-unit populations are selected. The separate hip-force window uses prescribed forces, not recruited motor cells. |

These are findings about constructor selection and source ownership. The audit
does not establish that an existing implementation is physiologically calibrated,
or that its test history qualifies it for this joined loop.

## Important distinctions to preserve

`RightingReflexTopology` already describes vestibular/proprioceptive righting
routes through vestibular nuclei, vermis, fastigial, reticular and spinal
structures. Some classification depends on named populations such as
`otolith_roll_left` and support-margin signals. That older routing is useful
design context, but a new sensory cell's stable identity must not be relabelled
as an old population merely to activate a righting branch. Actual source/contact
mapping and its receiving effect need explicit ownership.

The older `StandDrive` is also not interchangeable with a set of original
motor-cell discharges. Its bridge computes event count from drive magnitude and
adds wall-clock timestamps. Reusing those generated records as if they came from
the detailed motor-cell/axon pipeline would obscure the authority being tested.
The older implementation remains preserved; this audit does not remove it.

The active experiment uses `AvatarCanalBundleInput` and the retained coupled
canal mechanics. The separate reduced otolith projection is an available
integration candidate, not an already connected or calibrated gravity receptor.
Its parameter source, polarity, initial state and displacement scale must be
declared before coupling. Copying the canal fixture or choosing a gain simply
to obtain firing would not establish that calibration.

The body balance diagnostic and the neuronal sensory signal must remain
separate. A measured tilt or support-margin error can be shown in the editor
without claiming a sensory neuron detected it or that corrective neurons fired.
The older Unity `--standing-trial` still uses population commands; see
`DNNE_Unity_Standing_Observation_2026-11-20.md`.

## Integration decisions after the two pending outcomes

1. Review `native-active-feedback-20261204-260ae9` for actual completion,
   original source delivery, muscle force and body/head closure. Quiet activity
   remains a valid recorded outcome, not a reason to manufacture events.
2. Review `native-hip-muscles-20261204-db1842` for native delivery and preservation
   of the earlier quiet/lower-leg trajectories. Passing prescribed-force cases
   would not qualify hip recruitment, whole-body strength or knee support.
3. Make the first posture experiment's DNNE-side input explicit: identify the
   neuronal recipient and presynaptic stimulus/ongoing source that supplies
   postural drive. Keep any experimental stimulus labelled as such. It must not
   become a direct joint target or force command disguised as neural authority.
   Connecting the full cortical action-selection system is a separate decision;
   channel 16's existence alone neither requires it nor supplies that drive.
4. Reuse the original measured head/gravity boundary and audit the existing
   otolith mechanism for a declared sensory connection. Keep source clocks,
   physical units, stable cell/contact identity and unchanged biological kernels
   explicit. Do not claim an otolith source merely because the raw head record
   contains gravity. Proprioceptive and plantar support feedback also remain
   part of the standing integration work.
5. Extend recruited muscle coverage to coordinated support at ankle, knee and
   hip, with trunk support considered explicitly. Preserve the existing Avatar
   groups and source wrap/patella mechanisms. Do not transplant one TA parameter
   population across different muscles as anatomical calibration.

The first joined posture trial should expose the commanded neural input,
observed sensory spikes, receiving contacts, original motor spikes, applied
muscle forces and physical support/tilt together. A paused-on-open observable
world and causal cut controls can distinguish a correction from passive motion.
Standing, disturbance response and fall recovery remain separate outcomes.

## Checkpoint

The completed hip mapping `b2ee23` is already fully reviewed: all 44 component
cases and the independent checks on 30 hip and 44 lower-leg points passed with
the original bounds. See `DNNE_Native_Hip_Forces_2026-12-04.md` for the frozen
revision, original manifests and verified review backup.

Only `260ae9` and `db1842` await Paul's completion reports. No postlaunch process,
status, log or result for either was inspected in this audit. No third test was
launched, and no runtime source, equation, parameter or pending capture changed.
The DNNE/Avatar/World goal remains active and incomplete.
