# Measuring the cost of the Avatar feedback loop

## Decision

Keep the CPU reference. In the [previous olive timings](DNNE_Olive_CUDA_Timing_Results_2026-11-09.md) the matched 0.00625 ms step at 192 cells took 89.541 ms on CPU and 404.864 ms on CUDA. Larger batches of 3,072 and 12,288 yielded 1.314× and 1.363× speedups. Those figures describe one batch calculation. Choosing a GPU target in the movement loop requires measuring how much time goes to neuronal work, packet exchange, muscles, physics and recording.

## First window

The [study launcher](../tools/shared_spinal_study.py) freezes the Git source and prior reviews. The visible PowerShell window checks the [original failed heel recording](DNNE_Avatar_Contact_Results_2026-12-14.md) with the corrected sequence rule before any new simulation. Require all 22 intervals, 176 packets, 704 fibre steps and one original contact update. The old run stays FAILED. The next stages require eight independent timing-reader controls and 396 managed cases, including the 389 earlier controls. The new seven cover nested and repeated work, out-of-order closure, both regressing counters, exception cleanup, owner thread isolation and paired instrumented versus plain evidence on the managed peer. The final analysis requires both the five paired spinal histories and a fresh peer result.

This window tests the counters and causal checks. It runs no Unity player, live brain, GPU timing or speed comparison. The release probe and test assemblies compiled without warnings or errors. A separate Unity reference compile succeeded with seven existing unassigned-field warnings. The player build is still pending.

## Proposed native capture

Use the [plantar protocol](DNNE_Native_Plantar_Feedback_2026-12-14.md) with a fresh, isolated, paused player per case. Preserve two muscles with 294 motor cells, the original passive prelude, both vestibular inputs and eight sole fibres. Use matched cut and touch conditions at 8,192 and 16,384 vestibular steps per interval. The active measurement covers 16 intervals or about 80 ms. Physical time including the prelude reaches about 85 ms. Review the actual load onset and remaining feedback time. The old 45 ms duration would have missed the recorded landing.

- The ordinary mode writes settings and overall elapsed active time. The optional `--profile-native-plantar-feedback` additionally writes `cost.jsonl` and requests per-command Unity records. Timers never supply the biological or physics clock.
- The [host recorder](../tools/NativeMotorBridgeProbe/NativeFeedbackCost.cs) partitions elapsed ticks and current-thread allocated bytes into exclusive phases. Child work suspends the parent bucket. Track receptor and routing work, neuronal steps, motor cells, transport, muscle closure, body calls, read-only inspections and the cost of evidence. A neuronal step includes its internal synaptic work. Thread allocations omit work on other threads. Collection counts are process-wide. Sampled working set and managed heap are snapshots.
- The player records admission, operation and capture under the command identity and reply hashes. Physics timing is nested inside the operation. Player work overlaps host waiting. Adding player times to host times would count them twice. File exchange and observation overhead remain in the elapsed time.
- The [reader](../tools/analyse_feedback_cost.py) reconciles phases, step ownership, expected inspections including keepalives, command and response identities, session, clock frequencies, step totals and the gaps between intervals. Startup, passive preparation, shutdown and backup fall outside the active interval. The first cold interval is included.

Before interpreting cost, compare instrumented and uninstrumented histories at matched inputs and visibility. Check physical endpoints, original firing times, contact identities, conduction delays, force and receiver state. Preserve the original failure if a reader or a trajectory disagrees. A single recording cannot establish repeatable speed, whole-brain throughput, physiological recruitment or standing. Choose the next optimisation only after measuring observer cost and identifying a repeatable bottleneck.

## Controls launch

Source revision `5563bab79dc16123f2f4ff117a2d0391b2e06780` was pushed and frozen for `feedback-cost-controls-20261214-73a1d6`. The inventory contained 396 cases across 300 managed methods. Initial backup to `D:\DNNE-desktop-runs\UnityWorld` verified 2,530 files plus manifest. The interactive PowerShell task `DNNE-Vestibular-Convergence-fc5a9861e934` was launched. Await Paul's final footer before reading the results. Check the saved and new peer records separately, timing control output, case inventory, shared spinal records, managed runtime, binaries and both final copies.
