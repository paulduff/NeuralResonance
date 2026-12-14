# What reaches the head when Avatar's feet first touch the floor?

## Reason for this run

The two completed December 4 feedback captures ended at step 9, approximately 45 ms after the paused startup and 40 ms after the passive interval. Both feet read zero newtons in every saved sample. The original left foot starts at about 0.100 m. The box extends 0.035 m down to its centre and a further 0.040 m to its sole. That leaves about 0.025 m of clearance over the floor. The first trace is useful for early motion. It cannot establish what the sensors or muscles do when the feet bear weight.

The separate active input checks in [the vestibular review](DNNE_Active_Vestibular_Inputs_2026-12-14.md) show small signed responses. They do not measure a loaded impact. No neural gain, threshold, posture target or muscle strength is changed here.

## Protocol fixed before launch

- Use the named Unity player and two tibialis anterior paths retained in the completed original package. Verify the selected files against both copies. Preserve its FAILED status and separate successful saved-data review. The new study does not read a pending experiment.
- Require all 317 cases by exact test method and multiplicity. Eight new controls concern the replay decoder, 16 check the existing head adapter and 293 cover the prior active and mixed pathways.
- Reconstruct every material-point receipt from both archived sessions through the same decoder as live acquisition. Require the original configuration hash, session, contiguous physical clock, baseline and passive endpoint, exact native replies and derived samples. No interpolation.
- Use an isolated, visible player with a fresh session for each drop. Keep the original pose, geometry, gravity and no-joint-friction setting. Every physical endpoint is paused. The host explicitly requests one step at a time. No live brain, controller, muscle solver or balance aid. Both tendon tensions are zero throughout, so these are separate mechanical controls. The original muscle simulation could generate passive forces.
- Drop for 50 steps at the original nominal 5 ms, then 100 at 2.5 ms, then repeat the original setting. The steps use Unity's native float duration. Require identical initial states, and identical prelude states where step size matches. Do not equate a shortened first interval with a full one.
- Check all native requests, responses and the physical state before and after every stationary inspection. Recalculate the acceleration from successive point velocities. Resolve gravity minus acceleration in the measured right, down and forward axes. Retain the previous bounds of 1e-8 absolute plus 1e-10 relative on each derived component. Require exact repeated body states, skull observations and extracted measurements at the original resolution.
- Report both feet's sampled force, normal direction, impulse and any other contacts alongside each head input. Record the first positive load and impulse independently. Require both to occur in each extended capture. A positive reading alone does not establish sustained support. Peak forces and peaks of acceleration can change with the sampling interval. No physiological or timestep-convergence claim is made.

## Decision

Inspect only after the operator reports the final backup and footer. Check the paired physical and head histories, the actual contact interval, the change with smaller steps and the repeat. If there is a credible loading period, use the same recorded input for isolated active vestibular comparisons. Preserve the original unloaded comparison and any early failure. Keep the question of whether a motor response helps standing for a later closed-loop trial.

## Launch record

Pushed 31db722a25eeace2fb488a62abd8ed1a4be97bce. The bridge and test assembly compiled in Release with zero warnings and errors. PowerShell parsed and the inventory resolved to 317 cases in 251 methods. The prepared foot-load-20261214-6f5d22 package passed preflight and the D drive copy verified 2,599 files plus manifest before launch. An independent visible PowerShell launch was requested. No outcome has been inspected at this checkpoint.
