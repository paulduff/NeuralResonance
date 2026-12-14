# Foot contact, sensory voltage and vestibular receiving cells

## Completed recordings

Paul reported the final footer for each of the following. Checks used the completed folders and their protected D drive copies.

| Window | Evidence verified per copy | Finding |
| --- | --- | --- |
| active-vestibular-20261214-8f9390 | 3,043 files | 293 cases passed. Brief prescribed support and opposite rolls produced small signed changes. See [component results](DNNE_Active_Vestibular_Inputs_2026-12-14.md). |
| foot-load-20261214-6f5d22 | 4,040 files | All 317 cases passed. Both old histories reconstructed. The passive extension recorded foot contact at both step sizes and repeated the original step-size drop exactly. |
| native-feedback-signal-20261214-15951b | 2,470 files | Both original canal cells at both resolutions were below the observer crossing. The saved-signal review passed and did not run a neuronal model. The separate accounting review remains 91eb8e. The original 260ae9 analysis remains FAILED. |

The signal review checked 393,216 compact samples, their source archive, monotonic time and reported voltage ranges. At both resolutions the observed axon ranged over about 0.00041622 mV and peaked at −63.697885 mV. The two original canal cells share the same physical input. Both identities are in the right canal model. An upward 0 mV crossing is the existing event detector. The voltage gap to that crossing does not measure the voltage needed to initiate an action potential. No conclusion about learning, receptor defects or a physiological threshold follows.

### Physical history matters

The original active experiment had one passive interval and eight subsequent body intervals. It ended at about 45 ms while both feet still reported zero force. The [unforced extension](DNNE_Passive_Foot_Load_2026-12-14.md) uses the original body, pose and no-joint-friction setting with zero tension in both named tendon paths. Its post-prelude motion can differ from the original, which retained passive muscle forces.

| Nominal body step | First positive foot sample | First bilateral sample | Peak summed foot force | Recorded impulse sum over 250 ms | Peak magnitude of head signal at centre |
| --- | ---: | ---: | ---: | ---: | ---: |
| 5 ms | 70 ms | 70 ms | 5,638 N | 82.90 N·s | 76.63 m/s² |
| 2.5 ms | 70 ms | 72.5 ms | 11,979 N | 86.37 N·s | 160.70 m/s² |

The first fine-step sample is left only. No other link registered positive force in these recordings. The original 5 ms repeat matched exactly. The peak shape depends strongly on physical step size. The total recorded foot impulse differs by about 4.2% relative to the 5 ms result. These are sums of reported contact magnitudes. They are not estimates of sustained support, dynamic stability or anatomical impact stiffness. Do not calibrate a nerve gain from those peaks.

The `artifacts` reviews have the same window names with a `-review` suffix and matching copies in the D drive UnityWorld archive. The foot-load review manifest starts B65E2F1A, and the voltage review starts 4E27B5EE.

## Next experiment

Use an isolated replay of recorded head measurements through active sensory cells and the isolated DNNE vestibular nucleus. No player, command channel, old brain state, live service or artificial spikes. Keep the existing head clock, initial state, original loaded membrane and cable parameters, event detector and 0.25 ms contact delay. The two new downward projections use **1 nm per m/s² and zero offset**, one at each measured ear. This is the prior diagnostic sensitivity. It is not a measured human response or a new default. Both original rotation cells target index 17. The two additional fibres target indices 18 and 19 to distinguish their responses.

1. Require 319 component cases, including quiet and positive controls for recording actual receiving neurons. The optional observer reads the original double voltage, current and receptor variables after each completed tick. It retains a bounded side record until acknowledgement. Canonical frames, neuron updates and the learning rule stay unchanged.
2. Restore each unloaded recording, including the complete baseline and passive endpoint. Run the original two rotation cells with both gravity-sensitive cells present. Check every original compact canal row against the completed voltage evidence. Stop on a discrepancy.
3. For each new impact history, keep the motion continuous from startup to nominal 85 ms. The 5 ms and 2.5 ms recordings have different passive intervals. Use 8,192 and 4,096 neural subdivisions respectively to keep the same sensory step duration. Never resample a head endpoint or restart a fibre on contact.
4. Check each otolith projection against a separately evaluated held-input 80 ms filter. The previous endpoint drives the filter and the previous filtered value drives the cell. A contact seen at a physical endpoint cannot drive the preceding interval. The 15 ms after contact samples only the early response. Inspect charge, hair and calyx voltages, observed axon crossings, packet admission, actual receptor arrivals, receiving voltages and outgoing messages separately. The total is 1,851,392 sensory steps.
5. Review only after the final operator footer. A measured response at the vestibular nucleus still requires a separate closed-loop test with muscles, dynamic support, disturbances and recovery. Timings include diagnostic work and cannot establish a CUDA speedup.


## Launch receipt

Source f6fb7f79f93fc1a23ea73055250e58edcab3e8fe was pushed. The frozen package vestibular-load-20261214-9e7771 passed preflight. Its initial D drive copy verified 2,496 files plus manifest. The independent visible PowerShell task was started. No current result or live progress was inspected.

When Paul reports the final footer, verify both copies and source and binary inventories. Read window-status.json and check the saved replay accounting flag. Inspect analysis.json, the per-case summaries and load-analysis.json separately. If a stage failed, preserve the completed prefix and the status. Use the saved evidence for any possible analysis repair. No full physiological, CUDA speed, standing or recovery claim.

## Reviewed result

Paul reported completion of `9e7771`. [Evidence review](../tools/review-vestibular-load-20261214.py) verified 3,132 files in each copy, 2,445 archived Git files, the managed runtime and executable inventories. All 319 controls passed. The four summaries account for 1,851,392 sensory steps and 393,216 exact original canal rows. Review manifest SHA-256 `1E4CD2F03A49CB87CFCD9D429A63A0B2E03F0BEBA28ACE88E21595E8EB1BB695`.

| Replay | Largest hair-cell swing | Largest calyx swing | Largest observed axon swing | Most positive observed axon voltage |
| --- | ---: | ---: | ---: | ---: |
| Unloaded through 45 ms, both subdivisions | 0.00104 mV | 0.000426 mV | 0.000416 mV | −63.6979 mV |
| Drop through 85 ms, 5 ms steps | 0.2241 mV | 0.0797 mV | 0.0800 mV | −63.6206 mV |
| Drop through 85 ms, 2.5 ms steps | 0.4477 mV | 0.1709 mV | 0.1709 mV | −63.5729 mV |

Each swing is the largest single-source maximum minus minimum across the recorded interval. Both impact histories first loaded a foot at 70 ms. They stop only 15 ms later. The two recordings differ in physical input and passive interval. Their amplitudes do not demonstrate convergence.

The two canal and two otolith sources produced zero observed source events, arrivals, queued future arrivals and outgoing messages in all four runs. All three receiving targets had zero peak AMPA and NMDA. No evidence here points to a lost packet or failed synaptic learning. There was no spike to deliver. The 0 mV crossing criterion detects an action potential at the observed cable node. It is not an estimate of a biological initiation threshold.

The [equation audit](DNNE_Vestibular_Equation_Audit_2026-11-17.md) describes the nonquantal reference. The projection for the two gravity-sensitive cells is an experimental assumption. Test the excitability of the existing loaded nerve directly with an isolated electrical control, retaining the original membrane gates, integrity checks and observer. Keep that stimulus out of the live path. An evoked response would still leave spontaneous discharge, synaptic release, directional encoding under head motion and motor effects unresolved.
