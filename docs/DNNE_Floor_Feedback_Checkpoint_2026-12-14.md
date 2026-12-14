# Avatar and DNNE handover for 14 December 2026

Paul asked to finish for the day. All five recent windows have reported
completion. None is awaiting a footer. No paired Unity feedback player has
been prepared or launched. No live brain, saved brain state or World was
started during this handover.

## Reviewed results

The [review tool](../tools/review-feedback-prerequisites-20261214.py)
verified both copies of each package, the source against its Git revision,
and the managed binaries and runtime where applicable. The review files
are under `artifacts/<package>-review`, mirrored and checked under
`D:\DNNE-desktop-runs\UnityWorld\<package>-review`. Hashes below are
for the separate review manifests, not the original capture manifests.

| Package | Files per original copy | Review manifest SHA256 |
| --- | ---: | --- |
| feedback-storage-20261214-90f2d9 | 3139 | F519121F655CDB016034E1E551E27FD59AD8E5AD4A816E8674A0D2E8E69F7760 |
| sole-population-20261214-7aaee4 | 3233 | 7ED613767CDB52210616B9FAA38643215D3B665D46D797204ED2F8D37F9CF308 |
| floor-controls-20261214-ac895c | 3127 | AB126453D28C151E8818A9FF3FF3521470BDCC69D2B82367D454D4A68B885674 |
| standing-controls-20261214-76a7dd | 3127 | 41B60818C3B35F6242CB4ABF5BA350CCAD2D9F1BA628F361FAAED527B3F1E094 |
| ankle-moments-20261214-fbfc4a | 2574 | A0375EC3D2B36D91962D0A459AF962F5F94C74BEC80F2B07B56F4EFBDC92E8CB |

- The storage study reconstructed 388 original records containing
  50,833,360,389 bytes exactly. The prior files used 10,849,768,587 bytes
  and the new representation used 1,816,357,249 bytes. This measures disk
  usage. It gives no CPU or CUDA timing result.
- All 321 [attachment cases](DNNE_Measured_Muscle_Start_2026-12-14.md)
  passed. The 20 initial passive solutions covered five starts, both legs
  and two choices of dimensions. The floor repeat matched. Initial tendon
  tension was 1.5051 N left and 1.5205 N right for the selected dimensions.
  Carrying over the drop fibre states left about −0.02952 N and +0.02948 N
  mismatch respectively. Preserve the fresh solution for each leg.
- The 40 floor fixture cases passed, including 13 new attachment checks.
  There are 294 distinct tibialis anterior motor owners. No live muscle
  trajectory was exercised by these controls.
- All 35 [standing observer cases](DNNE_Standing_Motor_Window_2026-12-14.md)
  passed, including 14 new final-window checks. These cover classification
  of fixtures. They provide no observation of Avatar standing.
- The [ankle study](DNNE_Ankle_Directions_2026-12-14.md) passed 17 controls
  and reconciled 84 load intervals and 3,696 recorded point applications.
  The launch used the frozen 3a5fa5e package. No Unity rerun was needed.

## What the ankle result changes

A prescribed 40 N pull on tibialis anterior produced first X moments of
+1.734 and +1.744 Nm, left and right. Soleus produced −1.609 and −1.619 Nm.
The final X slot changes relative to quiet were +0.1083 and +0.1116 rad
versus −0.0779 and −0.0799 rad. Both muscles also moved the second axis.

Across the 355 passive endpoints on **each** side, tibialis anterior alone
could isolate none of the four signed projections. With soleus it could
isolate −X and −Z. All five mapped paths together could isolate every sign
of both axes at every sampled pose. This only establishes geometry with
one newton of freely allocated nonnegative tension. The five-muscle set
was sufficient here. We did not establish that all five were necessary.
The current active study still drives only tibialis anterior on each side.
Do not use the geometric weights as commands.

[Elias, Watanabe and Kohn (2014)](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1003944)
is a candidate source for the opposing muscle. Tables 2–4 and equations
2–7 separate the soleus motor pool, variable pennation, tendon mechanics
and passive fibre law. Those assumptions differ from the current
[calcium model](DNNE_Motor_Population_Source_2026-11-23.md). Source review
only. No parameters, spike generator, controller or new actuator adopted.

## First work after resumption

Prioritise the **floor** paired experiment. The earlier
[passive recordings](DNNE_Avatar_Contact_Results_2026-12-14.md) had
both feet loaded by 10 ms at the floor. Original drop contact began
around 70 ms, leaving little time for the same circuit to act within
the active observation window. Keep the original drop as a separate
control. Keep the two conditions and their timings separate.

1. Recheck Git and free space. The estimate for one full paired study
   including backup is 58,123,431,968 bytes before extra build files.
   About 91.4 GB was free during review. Check again before each study.
   Preserve both original and protected copies. Never overlap timing runs.
2. Use the existing [runner](../tools/native_plantar_study.py) with frozen
   floor revision e9e6dd0 and the reviewed values below. This command only
   prepares the package.

```powershell
& 'D:\DNNE-build-work\cylinder-reference-env-20261123\Scripts\python.exe' -I -B tools/native_plantar_study.py prepare `
  --timing-review 664126ECBE115E179A69130FF58872F355116EBC9B08FD201260597B12A8103F `
  --storage-review F519121F655CDB016034E1E551E27FD59AD8E5AD4A816E8674A0D2E8E69F7760 `
  --floor-review sole-population-20261214-7aaee4 7ED613767CDB52210616B9FAA38643215D3B665D46D797204ED2F8D37F9CF308
```

3. Verify the new package with its frozen backup script before using its
   visible independent PowerShell launcher. Run with the world starting
   paused. Expect 723 managed cases and eight sessions pairing cut and
   measured foot input at two resolutions with timing off and on.
   No live monitoring. Wait for Paul to report the final backup and footer.
4. Follow the [paired recording procedure](DNNE_Native_Plantar_Run_2026-12-14.md).
   Review the first changed input, spinal target, output, motor event,
   muscle force and body movement in order. Two background motor events
   in the earlier prescribed controls also occurred with touch disconnected.
   Look for a causal difference. Report timing separately from physiology
   and leave standing, fall recovery and walking unqualified.
