# Matching foot loads to the body clock

## Finding

In the [completed passive Unity recordings](DNNE_Loaded_Vestibular_Replay_2026-12-14.md), the finer drop recorded 6,679.3335 N on the left foot and 5,299.1987 N on the right at endpoint 29, about 72.5 ms. Each value exceeds the previous body frame limit of 5,000 N per foot. The same measurements fit the contact input range of 0 to 20,000 N. The two paths could therefore disagree on whether to accept one complete observation.

This explains a potential rejection when submitting a real impact through the body validator. It cannot explain the earlier absence of canal spikes. Those active histories ended at about 45 ms with unloaded feet and used the head input. The first positive load in the separate passive histories was at about 70 ms. The peak depends heavily on the physical timestep. Keep the original impulses, time intervals and forces together.

## Change under test

The body validator accepts foot loads above 5,000 N through the existing contact maximum only if four finite, nonnegative regional loads account for the total. Summing shares can introduce rounding, so the allowance is eight single precision spacings at the total. Hands, grip and ordinary body limits are unchanged. The body descriptor alone does not certify a paired contact.

AvatarPlantarInput takes a complete combined observation with explicit left and right contact identities. It checks agreement with the articulated foot measurements and the step duration. Both feet become available together at the endpoint. Retrying a delivery cannot create another sensory interval. A link force with a measured zero sole distribution remains distinguishable from a missing distribution. For a high link force without supported regions, the separate body validator still rejects the extended range.

Unity reports the sum of collision impulse magnitudes divided by the physical step duration. Its sole regions are allocations over qualifying contact points, expressed in newtons. They are estimates. These measurements alone cannot establish vertical ground reaction, skin pressure, anatomical fit or load receptor firing.

## Frozen replay

- Pushed source `6749e07180529c42d440c7fc70ba58db0622383a` relative to `6443730`.
- Package `D:\DNNE-build-work\plantar-input-20261214-19ac8f`. Initial backup verified 2,506 files plus manifest under `D:\DNNE-desktop-runs\UnityWorld`. The independent visible PowerShell task was started. Await the operator's final backup and footer.
- Require all 234 controls across 183 test methods, including 23 new cases. Replay the two short original recordings and the three passive histories from the verified foot-load archive. Use all 223 endpoints and 3,345 link contacts. Partition into packets of one and seventeen, retry each packet and each paired reading, and require identical saved output bytes between partitions.
- Check both descriptors, both impulses, all regional values, source identity and the original head clock. Preserve any rejected frame and its error. The study does not run Unity, create sensory spikes, drive muscles, change neuronal equations or access live saves.

After the operator reports completion, inspect window-status.json, focused.trx, paired.log, analyse.log and plantar-analysis.json where available. Verify the source archive, both inventories, managed runtime and backups. Resolve any failure against the original data. Keep the independent vestibular replay `9e7771` separate. If the paired input is sound, trace the existing Avatar cutaneous pathway before connecting it to this clock. Preserve the distinction between measured link load and estimated sole support.
