# Foot contacts in the active Avatar feedback loop

## Question

Can a force measured at a particular foot drive a touch fibre, reach the same spinal population as the brainstem input, and subsequently affect a motor cell? The [saved landing](DNNE_Plantar_Transfer_2026-12-14.md) and [paired spinal experiment](DNNE_Shared_Spinal_Input_2026-12-14.md) address different parts of that question. This candidate puts those parts on the same physical clock. No live selector, Unity controller, cell equations, training rule, saves or reference limits changed.

## What owns a sample

1. The [native host](../tools/NativeMotorBridgeProbe/NativeArticulatedBody.cs) remembers the command sequence that produced an acknowledged observation. A bind or inspection can advance the command sequence without advancing physics. Keepalive inspections can occur between any two steps. The saved passive replay keeps its original strict sequence check.
2. The [foot adapter](../tools/NativeMotorBridgeProbe/NativePlantarFeedback.cs) checks the baseline and actual passive endpoint against the body session, both hashes, time, physical step and original observation sequence. It requires both feet, the existing point and pair impulse checks and the horizontal floor. A missing file cannot establish silence. The passive interval supplies the first available load at the same epoch as the motor attachment.
3. At each complete physical endpoint, validate the new measurement before advancing any touch cell. For the interval just elapsed, hold only the preceding load. Retain the new value until the following interval. The last value remains unused when stopping. A failure preserves the accepted prefix and pauses advancement.
4. Each of eight fields has its own Merkel fibre and four trigger sites. Preserve one axon per field, original crossing times, separate contacts and the existing 2.5 ms conduction delay. Each fibre seals one packet per physical interval, including silence. The bilateral heel and forefoot contacts target spinal cells 8 through 11. This is the existing isolated sensitivity mapping. The coordinates and conducting delays have no human calibration here.
5. The [feedback loop](../tools/NativeMotorBridgeProbe/NativeCanalMotorLoop.cs) binds the original feet to the same body, clock and spinal anatomy. This closes the fixture packet inlet. The first publication of each interval retains the raw load, every sensory step and every admission. Further vestibular chunks retain progress and the sample digest. A repeated publication returns the same evidence. Movement still requires the existing motor, muscle and tendon pathway.

## Protocol peer

The candidate [controls](../tests/NeuralResonanceEngine.DNNE.Tests/NativePlantarFeedbackTests.cs) use an explicit managed protocol peer. They cover extra inspection commands, side identity, an input cut, first and final endpoints, paused intervals, repeated publications, corrupt or absent records, exclusive admission and preservation of the original passive replay rule. One positive control follows a prescribed left heel contact through 22 physical intervals. The [saved evidence check](../tools/analyse_plantar_peer.py) requires 176 original packets, 704 fibre steps, and one contact delivery and local update at the actual delayed time. A queued event alone is insufficient.

The independent visible PowerShell runner can stage these 16 cases alongside the 373 shared spinal controls using the `prepare-peer` mode of [shared_spinal_study.py](../tools/shared_spinal_study.py). This stage does not start Unity. Retain the full evidence and inspect only after the operator reports the final footer.

## Proposed native comparison

The opt-in `--native-active-plantar-feedback` mode requires a separately prepared, point-capable Unity player and explicit mixed vestibular inputs. The world initializes paused. The candidate preserves the original passive initial geometry and two tibialis anterior paths, 147 motor cells per side and **16 active intervals**. The [reported drop](DNNE_Avatar_Contact_Results_2026-12-14.md) first contacted the ground at about 70 ms. A 5 ms passive prelude and eight active intervals would finish at 45 ms. Extending the plantar cases to 85 ms allows the preceding measured foot load to reach the fibres after contact if the coupled motion remains comparable. Check the actual onset in each record. The separate canal and mixed vestibular protocols retain their eight intervals. A floor start needs a new validated passive muscle endpoint.

Keep the same eight anatomical fields in all conditions. The candidate samples 2 mm below the surface and 15 mm inside each corner, one declared geometry from the landing study. The cut condition supplies zero stress to the endings while preserving the actual point measurements. Compare cut and touch within each resolution. At 8,192 vestibular steps per interval use 32 steps per touch fibre. At 16,384 use 64. Since both resolutions change together, any difference between resolutions needs a separate attribution study.

Before a native launch, review the shared spinal and recorded foot replay outcomes, validate the managed peer, and freeze the player, inputs and analysis. Inspect the original point forces and firing times, delayed arrivals, motor recruitment and any resulting change in force separately. Even a fully reconciled short capture with these two muscles would leave full-body standing, disturbance rejection and fall recovery open.

## Managed peer launch

Revision `6684874ea3b03541117adc5a1df609ce82a0d75b` was pushed. Release builds of the probe and test assembly both completed with zero errors and zero warnings. The inventory counted 389 cases across 294 methods. Initial backup verified 2,516 files plus manifest. Independent visible PowerShell task `DNNE-Vestibular-Convergence-5e990f94653d` was launched for `plantar-peer-20261214-56aa59`. Paul reported its FAILED footer. All 389 cases passed before the separate reader failed on a command offset. See the [preserved result](DNNE_Avatar_Contact_Results_2026-12-14.md) and [saved reader and timing checks](DNNE_Feedback_Cost_2026-12-14.md).
