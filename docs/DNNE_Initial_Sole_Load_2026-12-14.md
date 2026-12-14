# Bringing the paused Avatar down to the floor

The [original active feedback](DNNE_Passive_Foot_Load_2026-12-14.md) ran for 45 ms, ending before either foot loaded. In the [measured passive drops](DNNE_Plantar_Contacts_2026-12-14.md) first contact occurred at 70 to 72.5 ms. The original lower foot origin is at 0.100000024 m, the higher at 0.100527108 m. With the box centre 35 mm below each origin and a half-height of 40 mm, that leaves about 25 and 25.53 mm above the floor. A standing experiment that begins there first measures a fall.

## Intervention

The opt-in isolated bridge reads the actual flat floor top and the bounds of both foot colliders and all other link shapes. The original attempt used [Unity's root placement operation](https://docs.unity3d.com/6000.3/Documentation/ScriptReference/ArticulationBody.TeleportRoot.html) once to translate the whole articulation vertically. Leave a one micrometre numerical clearance under the lower box. Keep the difference in sole heights. Do not move the floor, impose a stance angle, reset velocity, immobilize a link or correct the body on later steps. The unchanged original starts remain the default. The in-body coordinate origin uses the new initial pelvis height.

The [placement calculation](../UnityWorld/Assets/NRE/Runtime/SoleInitialPlacement.cs) rejects initially penetrating or non-feet-first setups. [Bridge](../UnityWorld/Assets/NRE/Runtime/ArticulatedTendonBridge.cs) records pre and post bounds before handing over to the ordinary isolated passive clock. The new command has no live service path. The original two tibialis anterior routes remain at zero tension. Neither a muscle population nor a neural controller is driving this experiment.

## Criteria fixed before execution

* Run 266 controls including 16 placement checks and all 250 previous cases plus eight separate Avatar build input controls. Build a separate player. Every physical endpoint starts or remains paused.
* Record new original-height and floor-level cases at approximately 5 and 2.5 ms. Repeat the 5 ms floor-level case in a fresh session. Keep all 355 endpoints, 350 actual advances, both feet and all three head observations. Each trial is 250 ms.
* Compare the two original drops to both previous reviewed recordings, including raw contact points. Require the same physical state, head, body and contact data after excluding only wall receipt time and session metadata. Require repeatability of the 5 ms placed trajectories and points.
* [Independent analysis](../tools/sole_start_study.py) reconstructs initial clearances from the saved geometry and link positions. Only inter-process instance numbers may differ in the mechanics identity. Preserve the exact fingerprint within each player. All 15 links must translate by the same amount to within 0.5 micrometres. Require unrotated frames and zero initial link and joint motion and joint forces. Keep the prior point and head criteria.
* Report the first positive normal impulse on each foot, bilateral intervals, other contacts, integrated early impulse, peak mean normal load, peak head signal and pelvis descent. The 45 ms window contains exactly nine or eighteen completed intervals. Record the early input condition separately. It requires at least one interval with both feet bearing positive normal load in every placed case, with no other load-bearing body contacts in that window, and valid mechanical controls. Presence of this input cannot establish sustained support or standing.
* If the controls pass and early input is present, use the saved initial pose to design the next active comparison with the original neuronal and muscle pathways. If a condition fails, retain it and distinguish placement, mechanical delivery, input availability and actual motor response. No tuning of spike thresholds or strength based on this passive diagnostic.

## Launch

Revision `bc2d8cce08c24cd2c1b80c7cff1de19e5de4ebba` is pushed. Both managed builds compiled without warnings or errors. The runtime compiled against the installed Unity references with seven warnings on existing WorldController reply fields. PowerShell parsed, and the declared inventory contains 266 cases across 203 test methods. The frozen preparation verified the prior recordings and reviewed originals. The initial D drive copy of `sole-start-20261214-0292ae` verified 2,666 files plus its manifest. The independent visible PowerShell task was started as `DNNE-Plantar-Points-892d1b4dee07`. Await the final operator report without monitoring.

After completion use the same two-copy, Git, player and managed inventory review as for 565cf6. Inspect the placement bounds and the per-step support records for each case alongside the mechanical and early bilateral results. The live editor still shows the previous regional estimates. Keep those distinguishable from measured point impulses in any viewer.

## Failed placement 0292ae

The [failure review](../tools/review-sole-start-failure-20261214.py) verified 4,333 files per copy and all 144 player files. Review manifest SHA-256 `72B121FFCF51A80469A1F8D7526324180171DAE402C53D12A1799DF13B084828`. All 266 tests and eight build checks passed. The player retained 152 original-height endpoints. The status flag for native execution was set only after a successful return, so its false value missed these actual player starts.

Before the attempted translation, the left and right gaps were 25.000 and 25.527 mm. The subsequent collider bounds read −6.312 and −3.762 mm with the reported pelvis transform unchanged at 0.88972849 m. This is inconsistent with a common rigid translation. Validation correctly stopped the placed case before hello or the first step. There is no placed contact interval to recover. Preserve this failed record and the original tolerances.

## Paused registration retry

The replacement places the inactive pelvis hierarchy once, then reactivates the same objects with the original self-collision exclusions. Record both scene descriptions before checking them for exact equality. Verify all 15 link displacements and zero linear and angular velocities before admitting the first physical step. Keep the original height, floor, joint, contact and time controls, including the 0.5 micrometre tolerance. Only the explicit isolated floor condition takes this path. The two original-height controls continue to exercise ordinary startup.

The frozen package includes the failed attempt's original bounds, stop evidence and review from both verified copies. The final PowerShell report now records evidence of individual player starts even when a later session fails. All five runs are passive. Even a successful early bilateral load only establishes that the next sensory experiment can receive a foot input.

## Retry launch

Revision `4c084ea712d986d0bdb6b8a12a4f503f57661396` is pushed. The Unity API compile succeeded with the same seven warnings. PowerShell parsed and the inventory retained 266 cases across 203 methods. The preparation verified the prior failed placement and protected evidence. Initial D drive backup verified 2,679 files plus manifest. Started independent visible PowerShell task `DNNE-Plantar-Points-92259a67a7cc` for `sole-start-20261214-40c4b7`. Await the operator's final report. Check the two copies, player, frozen sources, actual sessions, per-link and per-step data and sole-start.json before drawing conclusions.

## Failed registration 40c4b7

Paul reported the final failure. The [review](../tools/review-sole-registration-20261214.py) verified 4,348 files per copy, 144 player files, both runtime inventories and the 152 original-height endpoints. Review manifest SHA-256 `8299704DBC5401AB0B241C933A2FE081CEBA6836203AE82B110C14004805C342`. All 266 focused tests and eight build input checks passed. Placement reached the planned sole clearances of 0.976 and 528.060 micrometres. The largest error among the four recorded height shifts was 0.066 micrometres. The player stopped before the first placed physics step.

Every recorded mechanical field was identical except the sleep threshold on each of the 15 links. All 15 changed from zero to approximately 0.005 after reactivation. The retry restores the saved value on each original link before the full identity check. No parameter is excluded from comparison. Preserve both failed attempts, both original-height controls, the paired initial clearances, the time steps and the early load criteria.
