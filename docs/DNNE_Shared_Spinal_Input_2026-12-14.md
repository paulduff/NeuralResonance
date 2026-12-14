# Paired spinal input from heel fibres and the brainstem

## Why this connection matters

The [foot contact replay](DNNE_Plantar_Transfer_2026-12-14.md) owns a fresh isolated spinal population. Its output goes to a file. The [recurrent circuit](DNNE_Recurrent_Motor_Branch_2026-12-04.md) owns a different spinal population with its own clock and synaptic state. A discharge in the first experiment cannot reach a muscle in the second.

The opt-in construction gives plantar fibres direct synaptic contacts in the spinal population that already receives the vestibular nuclei and reticular formation. The projection back to the reticular formation remains intact. A downstream influence on the two detailed motor cells in this experiment would have to pass through actual spinal and reticular activity. There is no direct heel-to-motor connection in this experiment, no stand instruction and no ankle actuator. Whether an effect reaches a detailed cell is an open measurement.

## Source ownership

* The [recurrent circuit](../tools/NativeMotorBridgeProbe/ReticulospinalCircuit.cs) selects a dedicated isolated recipient key only with an explicit list of cutaneous inputs. Require the same biological session for the touch sources and any attached motor branch. Preserve the original unpaired keys, fingerprint and evidence format.
* The [recipient](../tools/NativeMotorBridgeProbe/VestibularProjectionReceiver.cs) accepts typed contiguous sensory packets before the next vestibular frame. A retained circuit frame accepts only an exact retry of a previously admitted packet. Track the original deliveries and descending work against the same capacity. The touch lane retains scheduled deliveries past the current window and releases its per-frame records on acknowledgement. Evidence includes the original packets, admissions, progress of all sources, receiving cell states, contact learning and outstanding events.
* Descending messages still undergo the original route reconstruction, identity, transmitter, conduction and target checks. [The paired inlet](../Structures/_SharedRuntime/IsolatedProjectionObservation.cs) is internal and restricted to the two named projections on that receiver. The public raw spike inlet stays closed for observed populations. Cutaneous messages retain their existing event and contact IDs. The ordinary descending path selects its own targets. Cell equations and learning rules are unchanged.
* Bound the spinal clock by every descending source and the strict earliest unknown plantar arrival. Silence is explicit. One slow fibre holds the clock even when other inputs have advanced. A delayed event must be applied exactly once at its known arrival. No completed time can be rewound.

## Planned controls and interpretation

The [373-case study](../tools/shared_spinal_study.py) includes 13 [new controls](../tests/NeuralResonanceEngine.DNNE.Tests/SharedSpinalInputTests.cs). Reject a mismatched session, epoch, recipient, projection, repeated source or unsafe delay. Check the unpaired and paired gates, retry while pending, and withheld silent fibre. With a 2.5 ms conduction delay, a 0.125 ms receiving grid and no first packet for one fibre, the last safe elapsed tick is 2.375 ms. A second stage checks resumed delivery.

Four conditions vary the two heel stimuli and the existing prescribed vestibular nucleus drive independently. A fifth replays the combined condition with one-step packets and the opposite admission order. Each active heel receives one quarter millisecond of 1,200 Pa prescribed internal stress followed by release. The model integrates both fibres through 50 ms and the nucleus control through 40 ms. Two actual sensory events, one per side, must reach cells 8 and 10 through the established cutaneous projection. The quiet control supplies zero stress throughout. These are the previously tested isolated stimuli. They say nothing about how much stress a human foot would experience.

Hold the neuronal anatomy fixed across comparisons. Confirm each actual contact, original identity, conduction time and local presynaptic update. Verify the repeated delivery order comparison across receiver histories, cell states, synapses and motor output. Recurrent emissions receive fresh GUIDs in each execution. The original recordings keep these identifiers. Only their execution-specific message IDs are removed for the cross-run comparison. The plantar and motor IDs remain intact.

Report changes to receptor activity, membrane voltage, spinal and reticular output and detailed motor-cell spike trains separately for each level of nucleus drive. A response in the spinal population does not imply recruitment of the downstream motor cells. A negative downstream result remains evidence. Preserve compressed original frames and decoded comparison records, the final status and both verified copies. No inference about standing, physiological calibration or a live closed loop follows from these fixtures.

## Launch

Pushed revision `3cb4d62391f7811428b73d007b931f00bfb69a52`. Both Release builds compiled cleanly. The inventory counted 373 cases across 288 methods. The initial D drive backup verified 2,512 files plus manifest. Started independent visible PowerShell task `DNNE-Vestibular-Convergence-6e5ba71211f5` for `shared-spinal-20261214-5201af`. Wait for the operator's final report before opening results. Verify both full copies, source revision, binary inventories and the five pairs of compressed recordings before interpreting shared-spinal.json.
