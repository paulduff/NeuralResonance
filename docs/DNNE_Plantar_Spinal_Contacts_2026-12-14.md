# Touch fibres to spinal contacts

## Boundary

The [prescribed stress comparison](DNNE_Merkel_Fibre_2026-12-14.md) retained 64 original events across seven histories at each resolution. Test the 0.25 ms histories entering an isolated full DNNE spinal population through the existing glutamatergic `cutaneous_reflex_afference` projection in [connectivity](../connectivity/dnne-connectivity.json). Keep the direct legacy input and service configuration untouched.

Touch afferents have spinal recipients. The [mouse mechanosensory dorsal horn study](https://pmc.ncbi.nlm.nih.gov/articles/PMC5236062/) describes distinct cell populations and local circuits there. DNNE currently groups the relevant spinal route under SpinalCordMotor. This experiment uses that population with its Izhikevich cells and contact-local STDP. The four designated recipients are test addresses in this isolated population. They have no connection to a motor unit here. This does not reproduce dorsal horn cell classes, validate a direct synapse onto a motor neuron or establish a human conduction delay.

## Delivery and timing

* Preserve the actual fibre's event ID, activating cluster, source time, completed interval, ordinal, named side and sole region. A source owns its fibre from the initial step. The packet carries every event and explicit progress through quiet intervals. A sealed packet prevents further advancement until acknowledged.
* The optional plantar origin requires the declared spinal projection and a fresh isolated spinal instance. The existing vestibular wire shape, source IDs and target remain unchanged. A mixed spinal and vestibular recipient is rejected. Send no pain, withdrawal or righting tags. Select test cells 8 and 9 for left heel and forefoot, 10 and 11 for right heel and forefoot. Fields on the same side can share a cell while retaining separate synapses. No action or body output is applied.
* The simultaneous presentation of seven separate controlled stimuli is a new convergence fixture. Require all 11,192 original rows to reproduce byte for byte at the source. Continue each history with prescribed zero stress to a common 1,824 ms duration. Retain after-discharges and fail if additional events occur. This continuation is an experimental condition, never a rule for missing live measurements.
* Use 2.5 ms remaining delay, one release quantum, reuptake rate 8 and reference metabolic supply for this diagnostic. The delay and release values are chosen controls. The receiver must stay strictly within every fibre's arrival horizon. It advances only through the observed physical interval. A spike must arrive at its own crossing time plus the delay, including between tick boundaries.
* Run 332 controls including 15 new cases. Compare one-step packets against 17-step packets in reverse source admission order, retry every packet and require one admission and one actual integration for each original event. Observe before and after each presynaptic learning operation. No other contact may change during that operation. Require 64 arrivals, five distinct contacts, a receptor response at each of the four target cells and no unprocessed deliveries. Compare event streams, actual arrivals, learning records and all 7,296 target observations byte for byte across the partitions. Keep all outbound records separate from commands.

This study does not establish a correspondence between Unity force and internal stress, sensory physiology, balanced motor recruitment, independent coupled trajectory accuracy, live authority or standing. Preserve all failed recordings and the verified originals.

## Launch record

Source `8c635996f06e8c9641fa439eb866444b73018d42` is pushed. The release assemblies built without errors or warnings. The frozen package `plantar-ingress-20261214-85ef65` passed its input checks. The initial D drive backup verified 2,483 files plus the manifest. The independent visible PowerShell task was started without live monitoring.

After Paul reports its final footer, verify the two inventories, binary hashes, runtime and archived source. Check the 332 control results and the two relay summaries. Inspect plantar-ingress.json and the original event, admission, delivery, learning and target records independently of the completion flag. Keep the 9e7771 vestibular replay separate.

## Reported and reviewed

Paul reported completion of `85ef65`. [Review](../tools/review-plantar-ingress-20261214.py) verified 3,095 files in each copy, 2,465 Git files, executable inventories and unchanged managed runtime. All 332 tests passed. The review backup manifest SHA-256 is `3D17432B6AA670928407BF3A95838F3F6AAAC2D56D8F7D276B2A142BDF1C2D84`.

Both 51,072 single-step packets and 3,010 grouped packets delivered the same 64 source events. Cells 8–11 received 31, 10, 13 and 10 arrivals respectively. Every arrival was applied at its own recorded crossing plus 2.5 ms. Five contacts participated. All four cells showed an AMPA response. The 64 presynaptic operations changed a weight 47 times, with other contacts unchanged during each operation. Event, arrival, contact and 7,296 target-sample records matched byte for byte between schedules. Each retained 26 outgoing messages and sent zero body commands.

This establishes repeatable delivery from prescribed internal stress. A live foot still needs a measured load distribution and a justified tissue model. The current pressure display divides total foot force equally among support points. Check the raw point impulses before using those shares for sensory input. Neither this run nor a contact load alone demonstrates a corrective reflex or standing.
