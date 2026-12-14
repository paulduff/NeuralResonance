# Following a measured foot load through Avatar

## Question

Does a measured landing change neural output and muscle force? The [shared spinal result](DNNE_Avatar_Contact_Results_2026-12-14.md) reached cells 8 and 10, with a maximum voltage difference of 6.279868 mV. Motor firing was identical with the prescribed heel input connected and cut. Two motor spikes also occurred in the cut control without evoked nucleus drive. A spike count alone would be misleading.

The [native candidate](DNNE_Native_Plantar_Feedback_2026-12-14.md) retains the original two tibialis anterior paths, 147 units each, a passive step and 16 active steps. The initial placement, measured head motion, four vestibular sources, eight sole endings, recurrent brainstem and spinal connections, and motor population use the same definitions within each pair. Keep the real contact record in both arms. The cut arm supplies zero stress to the nerve endings only. No injected spikes, added balance command, artificial support or change to synaptic strength is part of this comparison.

## Analysis prepared on 14 December

[The receipt reader](../tools/native_plantar_receipts.py) checks each load against its Unity command, point measurements and acknowledged endpoint. It recomputes stresses at the 32 sites from the original floor impulses using the earlier independent pressure calculation. The 2 mm depth and 15 mm inset are assumptions. The only stress an ending can use is from the preceding acknowledged endpoint. Initial placement establishes identity. The last sample has no following interval.

Trace each original spike through its packet, scheduled 2.5 ms delay and actual spinal delivery. Require a local update at the right contact and preserve the other contacts during that update. Count pending events separately. Keep the four target cell readings for each spinal tick. Check the original vestibular activity, recurrent outputs, descending packet receipts, individual motor inputs, membrane samples, motor axons, muscle arrivals, tendons and Unity point forces. Use the 2.0625 ms axon delay and the next physical interval for applying updated tension.

[The paired analysis](../tools/native_plantar_analysis.py) expects separate fresh sessions in `plain` and `profile`, each with `cut-8192`, `touch-8192`, `cut-16384` and `touch-16384`. Both sensory resolutions vary together, so a difference between resolutions needs follow-up. The world starts paused in every session. The harness explicitly advances the isolated body. The planned eight sessions cover 128 active physical steps, 432 original head samples including startup, 1,024 plantar packets and 1,024 point force applications.

1. Preserve full session identities when checking original deliveries. For paired comparisons use biological event content, cell identity and timing, excluding per-session message identifiers. Reject a mismatched initial load or a response preceding delivery.
2. Report the earliest measured load, first used load, first spinal arrival, remaining physical time and deliveries after the physical horizon. No usable load leaves the comparison uninformative about touch. Even instant motor recruitment needs the axon delay and a subsequent body step to affect the recorded pose. Passing that minimum time check cannot establish enough time for the real circuit.
3. Report the first changed target, spinal output, reticular output, motor membrane, motor spike, axon arrival, force and body state individually. Check identical background events by time and source. An unchanged motor output with changed sensory voltages is a possible result. A body state difference alone cannot establish improved posture.
4. Compare the recorded signals and force histories with timing enabled and disabled. Preserve the differences before rejecting a mismatch. Keep [cost measurements](DNNE_Feedback_Cost_2026-12-14.md) separate from any CPU/CUDA speed claim. The original eight-interval reader and the earlier failed experiment remain unchanged.

## Execution status

This is an analysis candidate. Its [20 controls](../tools/test_native_plantar_receipts.py) have been inventoried by import and source inspection only. The next frozen PowerShell runner should execute them with assertions enabled using `python -I -B source/tools/test_native_plantar_receipts.py` before a new capture. Run the analysis once the separate session directories are complete and retain the output in a new directory. Review the timing and [storage](DNNE_Native_Feedback_Storage_2026-12-14.md) results and budget space for both full copies before launching Unity.

No new native result is claimed here. These checks cannot establish independent trajectory accuracy, human sole calibration, native whole-brain authority, standing or fall recovery.
