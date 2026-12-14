# Matching foot loads to the body clock

## Finding

In the [completed passive Unity recordings](DNNE_Loaded_Vestibular_Replay_2026-12-14.md), the finer drop recorded 6,679.3335 N on the left foot and 5,299.1987 N on the right at endpoint 29, about 72.5 ms. Each value exceeds the previous body frame limit of 5,000 N per foot. The same measurements fit the contact input range of 0 to 20,000 N. The two paths could therefore disagree on whether to accept one complete observation.

This explains a potential rejection when submitting a real impact through the body validator. It cannot explain the earlier absence of canal spikes. Those active histories ended at about 45 ms with unloaded feet and used the head input. The first positive load in the separate passive histories was at about 70 ms. The peak depends heavily on the physical timestep. Keep the original impulses, time intervals and forces together.

## Change under test

The body validator accepts foot loads above 5,000 N through the existing contact maximum only if four finite, nonnegative regional loads account for the total. Summing shares can introduce rounding, so the allowance is eight single precision spacings at the total. Hands, grip and ordinary body limits are unchanged. The body descriptor alone does not certify a paired contact.

AvatarPlantarInput takes a complete combined observation with explicit left and right contact identities. It checks agreement with the articulated foot measurements and the step duration. Both feet become available together at the endpoint. Retrying a delivery cannot create another sensory interval. A link force with a measured zero sole distribution remains distinguishable from a missing distribution. For a high link force without supported regions, the separate body validator still rejects the extended range.

Unity reports the sum of collision impulse magnitudes divided by the physical step duration. Its sole regions are allocations over qualifying contact points, expressed in newtons. They are estimates. These measurements alone cannot establish vertical ground reaction, skin pressure, anatomical fit or load receptor firing.

## Reviewed result

Paul reported the final footer. All 234 checks passed. The completed replay reconciled all 223 endpoints and 3,345 contact frames at both packet sizes, including the high impact. No input was rejected. The recorded foot histories from the two original short trials were unloaded. The loaded histories first registered force at about 70 ms. The two packet partitions yielded identical paired output files within each case.

The [review](../tools/review-plantar-input-20261214.py) verified 3,110 files in each copy, 2,451 Git files, the selected managed runtime and both binary lists. The five review files also have a verified D drive copy. The original manifest starts 865473D1 and the review manifest starts A617487F.

The legacy contact path selects hemispheres using pelvis-relative X with a bilateral band of ±35 mm. In the two distinct passive drops 7 of 74 and 14 of 145 loaded foot observations fell in this band. The repeat reproduced the first count. These are location counts, not measured dispatches. Anatomical source identity must follow the named sole field through the midline. The older contact path generates messages directly from normalized mechanical drive, so it cannot establish observed primary fibre firing.

## Frozen replay

- Pushed source `6749e07180529c42d440c7fc70ba58db0622383a` relative to `6443730`.
- Package `D:\DNNE-build-work\plantar-input-20261214-19ac8f`. Initial backup verified 2,506 files plus manifest under `D:\DNNE-desktop-runs\UnityWorld`. The independent visible PowerShell task completed.
- Require all 234 controls across 183 test methods, including 23 new cases. Replay the two short original recordings and the three passive histories from the verified foot-load archive. Use all 223 endpoints and 3,345 link contacts. Partition into packets of one and seventeen, retry each packet and each paired reading, and require identical saved output bytes between partitions.
- Check both descriptors, both impulses, all regional values, source identity and the original head clock. Preserve any rejected frame and its error. The study does not run Unity, create sensory spikes, drive muscles, change neuronal equations or access live saves.

The saved measurements do not supply internal stress at a skin receptor. Validate a neuronal response to prescribed internal stress separately before studying the mechanical transfer from the Avatar sole.
