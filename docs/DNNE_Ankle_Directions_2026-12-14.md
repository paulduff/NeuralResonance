# Which way can each ankle pull?

The [active feedback experiment](../tools/NativeMotorBridgeProbe/NativeFeedbackPopulation.cs)
connects a slow tibialis anterior population on each side. Avatar also has
other muscle mechanics. The [named paths](DNNE_Muscle_Frame_Mapping_2026-11-23.md)
gave ten individual prescribed pulls in the native player. The earlier
maximum response covered all joints and discarded the sign. It cannot tell
us whether Avatar could oppose a lean in either direction.

## Saved evidence only

The [study](../tools/ankle_moment_study.py) reads the completed packages
`named-muscle-native-20261123-998900` and `sole-start-20261214-4c1b0c`.
It pins their original manifests, verifies the selected files in both
copies and freezes those files in a new directory. It runs no player,
muscle dynamics, nerve model or live world.

1. For all 12 named trials retain the original quiet prelude and all
   seven subsequent intervals, including quiet and inspected controls.
   Pair the 44 application points with the body **before** each step.
   Verify all 3,696 positions and forces against the ordered anchor
   declarations, original force and length bounds and float32 delivery.
2. Resolve each moment about the child ankle pivot using the foot's world
   rotation and its own joint anchor rotation. Include every guide on that
   foot. The moment from the rounded force must agree with the ideal
   projection within the lever-weighted rounding error plus 1e-13 Nm.
   Independently rotate just the foot points by ±10 and ±5 microradians.
   Both negative centred length derivatives must agree with the unit
   tension moment arms within 2e-10 m. These are spatial projections.
   At finite rotations they need not equal generalized joint torques.
3. Subtract the paired quiet joint readings at each matched physical time.
   Report the first, final and signed peak changes in the same-side
   [packed slots 0 and 1](../UnityWorld/Assets/NRE/Runtime/JointCoordinates.cs)
   for X and Z. Reproduce the original all-joint endpoint maximum as a
   separate control. A moment and a movement can have different signs in
   a constrained body. Retain both.
4. Transform the same anchor declarations onto each of 355 recorded
   passive poses. Verify matching link geometry and the two declared
   tibialis paths. Check those two lengths using the original maximum
   point error on both ends of each segment. The other eight paths are
   geometric estimates in these poses. Require exact floor repeat results.

## What to look for

For each side, group 1 uses tibialis anterior, group 2 adds soleus, and
group 5 includes all five mapped muscles. The [calculation](../tools/ankle_moments.py)
asks how much of each signed X or Z component is possible if the other
projection must cancel. Spend one newton of total nonnegative tension.
At a maximum, one or two muscles suffice for the two equality constraints.
Save the weights, achieved projections and unresolved cases. A missing
solution means cancellation is impossible at this budget. A solution
with zero or negative signed arm cannot supply that direction. The 1e-9 m
margin distinguishes small numerical residuals only. Inspect magnitudes,
changes with pose and sensitivity to placement before selecting muscles.
A small coupled sideways moment may be acceptable in standing.

Possible combinations are geometric diagnostics only. Do not feed these
weights to the body as commands or reuse the tibialis motor population
as calibration for another muscle. Muscle-specific force, recruitment,
natural sensory drive and recovery still require separate evidence.

## Execution

After committing and pushing, prepare with `tools/ankle_moment_study.py prepare`
using the established isolated Python interpreter. Verify the initial D drive
backup, then launch the frozen `tools/start-plantar-point-window.ps1` with
`-PackageDirectory` pointing at the new package. The visible window runs
[17 controls](../tools/test_ankle_moments.py), the saved analysis and final
verification. Review only after the operator reports its footer. Preserve
`projected-pulls.json`, `passive-geometry.json`, `ankle-moments.json` and the
two protected copies. Keep this separate from timed player sessions.
