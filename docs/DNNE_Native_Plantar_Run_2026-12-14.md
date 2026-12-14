# Measuring what changes when Avatar feels a landing

## Completed reader and timing controls on 14 December

The [review](../tools/review-feedback-prerequisites-20261214.py) verified both copies of each completed package, the frozen sources against Git, and the managed binaries and runtime where present. It ran no simulation. The review directories under `artifacts` have the original folder name followed by `-review`. The matching copies under `D:\DNNE-desktop-runs\UnityWorld` have the same suffix.

| Package | Files per copy | Git files | SHA256 of review manifest |
| --- | ---: | ---: | --- |
| `plantar-reader-20261214-f730ad` | 2548 | 2526 | `0298F215D366C3FCFB4F6BA23B13009BE93FDECBD34F2DEA1EC59ED142275F84` |
| `feedback-cost-controls-20261214-73a1d6` | 3138 | 2513 | `664126ECBE115E179A69130FF58872F355116EBC9B08FD201260597B12A8103F` |

All 26 reader controls passed. Each quiet recording accounted for 548 routed nonmotor events, with 328 received and 220 in transit at the boundary. Each driven recording accounted for 633, with 405 received and 228 in transit. The 15 packets admitted by the motor pool carried 512 events in quiet conditions and 527 under the prescribed drive. These are inputs to the cells. Each history had two motor emissions, including with touch disconnected. None can be attributed to touch on this evidence.

The timing study passed 396 managed cases and eight Python controls. Both the retained failed `56aa59` recording and the new prescribed body run had 22 intervals, 176 packets and one touch spike delivered to contact `10b30b55-b59e-b3ed-0f71-97a56528c8b7`. It left at 1000.12589764243 ms and arrived at 1002.62589764243 ms. The corrected reader accounted for both inspections after a step. Preserve the original failure. Neither study measured Unity speed or tested standing.

## Saved recording checks

Before using the new [reader](DNNE_Native_Plantar_Accounting_2026-12-14.md) on new Unity output, check its central routing on all five raw [shared spinal recordings](DNNE_Avatar_Contact_Results_2026-12-14.md) from `5201af`. These are completed controls. The explicitly prescribed nucleus volley is available in the two projection packets. Check that both packets agree on the original events. The spinal and reticular events have independent receiver step records, so require each spike exactly once in order on every declared branch. Check individual arrivals against the original packet bytes and the recipient clock. Only events still in transit may remain pending. Match motor packet admissions to the reticular output and the independently recorded motor input counts.

The [study](../tools/native_plantar_study.py) has a separate `prepare-reader` mode. It requires the two verified copies of the original files and their review. Freeze those files, the original connectivity, the repository revision and Python dependencies. Back up the new package before starting the [PowerShell window](../tools/start-plantar-point-window.ps1). This mode runs 26 synthetic controls followed by the five recorded histories. It exits through the normal preservation and backup step without building a player, advancing the neural model or accessing unrelated runs.

### Reader launch

The standalone reader package `plantar-reader-20261214-f730ad` uses source revision `a1aae116e75433a8e08f65bd327a1f261cd66f4e`. Preparation verified the original records, review, connectivity and frozen dependencies. The initial D drive backup verified 2,541 files plus its manifest. Interactive task `DNNE-Plantar-Reader-64c3046c054d` received the launch request. Await the final footer before review. The native candidate below has not launched.

## Native candidate

Use the separate `prepare --timing-review <sha256> --storage-review <sha256>` mode only after completed timing and storage reviews. Arguments identify the two actual review manifests. The source must match the reviewed runtime from `9d5a573`. Pin the five original mechanical and sensory inputs to the protected version in `260ae9`, retaining that failed run and its separate successful analysis. Preserve the current connectivity, explicit otolith selection, Avatar assets, Unity metadata, numerical settings, program identities, entire source archive and control inventory.

The same independent PowerShell launcher can run the following stages.

1. Check 26 analysis controls, eight timing controls and 690 managed cases across 513 methods. Use the fresh shared spinal evidence to check the central reader again. Perform eight checks on the Avatar build inputs. Build a dedicated Unity player outside the original project.
2. Forecast both copies of the proposed recordings using the measured packed bytes and packet counts. Include the remaining backup of the package. Before the second recording, also use the actual first recording size if larger. This is a capacity estimate. Different event histories and additional evidence can still change storage requirements.
3. Use eight new paused, visible Unity sessions. Record four conditions first without and then with detailed timers. The harness issues explicit physical steps. Each resolution pairs cut and measured sole input. Never replay commands into a live brain or supply prescribed motor activity.
4. Require the original samples, contact histories, spikes and forces to reconcile. The planned totals include 6,340,608 combined vestibular and plantar advances, 1,024 sole packets, 128 active physical intervals, 432 head receipts including startup and 1,024 native point forces. Keep both recordings and the differences if the comparison fails.
5. Preserve the resulting package and verify its D drive backup. Wait for the operator's completion report before reviewing. Read `feedback-summary.json` alongside `accounted/result.json` and the individual case evidence.

A single paired result measures the cost of this isolated CPU path in that run. The largest exclusive host phase and the ratio of instrumented to plain elapsed time can guide the next investigation. They cannot justify a CUDA change without a repeatable end-to-end comparison. A measured effect on these two muscle populations also leaves standing, recovery and whole-body movement open.
