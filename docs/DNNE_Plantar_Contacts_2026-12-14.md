# Measuring load under the feet

## Question

The [touch study](DNNE_Plantar_Spinal_Contacts_2026-12-14.md) delivered the original signals to isolated spinal cells. Those signals began with prescribed internal stress. For real foot contact the current [display](../UnityWorld/Assets/NRE/Runtime/PlantarPressure.cs) allocates the entire foot's scalar load equally among upward contacts. A single contact carrying most of a heel strike and several lightly loaded neighbours could appear evenly loaded. A wall impulse could also enter that total.

Unity exposes [an impulse for each contact point](https://docs.unity3d.com/6000.3/Documentation/ScriptReference/ContactPoint-impulse.html) and [a total for the collision](https://docs.unity3d.com/6000.3/Documentation/ScriptReference/Collision-impulse.html). Check whether these two observations reconcile on the actual articulated body. No conversion to pascals, tissue response, nerve spikes, righting action or motor command is proposed here.

## Frozen controls

* Start the isolated tendon bridge paused. Repeat the original zero-tension drops from `foot-load-20261214-6f5d22` under the same named body, gravity and joint settings. Use 50 steps at approximately 5 ms, 100 at approximately 2.5 ms and a fresh 50-step repeat. All 203 initial and advanced endpoints must preserve the original state JSON and all decoded body, contact and skull data except wall receipt times. Require the same raw foot measurements between drop and repeat.
* Only the opt-in bridge records the extra observations. The [observer](../UnityWorld/Assets/NRE/Runtime/PlantarContactCapture.cs) copies collision data immediately, then uses the same post-step box frame as the display. Record both feet, including empty steps. Bind once to the session, real advancing sequence, physical step, state and observation hashes. Passive inspections cannot add a sample. Keep all raw records before reduction.
* The [Avatar reader](../src/NRE.SimAvatar/AvatarPlantarImpulse.cs) compares the summed point impulse vector with the collision impulse up to one overall sign per collision. Use the smaller vector residual, with tolerance 0.000001 N·s plus 0.00001 times the larger of the collision magnitude and sum of point magnitudes. Require normals within 0.00002 of unit length. For compression pick the sign of the largest absolute normal projection per collision. Flag any opposing component below −0.00000001 N·s. Retain tangential magnitudes and normal-only residuals. A failed check leaves the estimates diagnostic. Never replace missing values with equal shares.
* Use the existing upward normal threshold of 0.5 and foot-local left/right conventions. Keep rejected directions separate. Report heel medial, heel lateral, forefoot medial and forefoot lateral impulse, the impulse-weighted local centre and the interval mean normal load. An unloaded foot has no centre. These are support observations on a box collider. A contact facing upward is not proof of anatomical skin location.
* [Independent reduction](../tools/plantar_point_study.py) checks the supplied coordinates, original link totals, old regional distribution, raw vector accounting and host calculations. Match host calculations within absolute 1e-10 or relative 1e-9 and the single-precision display within 0.0001 N or relative 0.00002. Require both feet to load in every capture. Report half the summed absolute differences in regional fractions to separate a change in load distribution from a change in total magnitude. Do not require the equal-share distribution to be right or wrong.
* The dedicated [PowerShell window](../tools/start-plantar-point-window.ps1) runs 250 focused cases including 16 new ones, eight Unity build input checks and a separate Unity player build. It preserves original source, model attribution, managed dependencies, raw native data, analysis and final backup. No live DNNE or existing saves are required.

This is a check of the measurements used to locate loads. Estimating stress within the sole needs a separate physical model and calibration. The live wire and editor still show the previous estimates.

## Launch record

Pushed revision `d67a7e260cc11a6a75843c03990ed34f92227722`. The two managed projects compiled cleanly. The separate runtime compilation against Unity assemblies succeeded with seven warnings. This excludes the actual Editor build and execution.

Frozen package `plantar-point-20261214-565cf6` passed preparation. The initial D drive copy verified 2,498 files plus its manifest. The independent visible PowerShell launch was accepted as `DNNE-Plantar-Points-719046e3c992`. Await Paul's report without live monitoring.

After the final footer inspect the status and saved logs. Verify the completed work and backup inventories, Git source, runtime before and after, test and probe assemblies, player files and the eight Avatar build controls. Review the three point summaries and original records individually. If any criterion fails preserve all captures and diagnose from saved data before considering another drop. The vestibular run has its own independent reporting boundary.

## Reviewed outcome

Paul reported completion of `565cf6`. The [saved evidence review](../tools/review-plantar-point-20261214.py) verified 4,426 files in each copy, 2,473 Git files, 144 player files, test and probe inventories and the managed runtime. Review manifest SHA-256 `89A70FEB254460FFF1249C9231AC11577B32728418867B37F8884C18FA3347AF`. All 250 focused cases and eight build controls passed. The native player built without errors or warnings.

The 203 endpoints retained the original body states and observations. The repeat reproduced the raw contacts. The independent reduction and Avatar reader agreed on all 1,404 points in 351 collision callbacks. The largest vector residual consumed 1.10% of its allowed bound. Both clocks had zero recorded tangential and excluded impulses, so wall and shear handling still have component evidence only.

| Step | First loaded left heel share | First loaded right heel share | Total normal impulse | Impulse-weighted distribution difference |
| --- | --- | --- | --- | --- |
| 5 ms | 81.00% at 70 ms | 79.20% at 70 ms | 82.90 N·s | 33.02% |
| 2.5 ms | 81.20% at 70 ms | 79.16% at 72.5 ms | 86.37 N·s | 34.65% |

The original estimate assigned each heel 50% at first loading. At 5 ms the measured local centres were 77.5 and 73.0 mm behind the respective box centres. The maximum single distribution difference of 75% occurred even on a 0.045 N·s sample. Weighting by impulse shows the unequal distribution also matters on heavier samples. This is a solver observation on simplified feet. It does not determine human stress or sensory response. Preserve the old estimator for historical comparisons and identify its output as an estimate.
