# Preserving the next Unity feedback recording

The earlier full-population Unity recordings in `native-active-feedback-20261204-260ae9` contained 130 and 258 large strings. The [saved accounting](../tools/native_feedback_reanalysis.py) retains the original failure and its separate successful analysis in `91eb8e`. The uncompressed strings total 50,833,360,389 UTF-8 bytes. Even with individual gzip compression, the finer case alone occupied 7.18 GB in its text directory. D had approximately 97.6 GB free during planning.

Each physical interval repeats large sections of the same mechanical history, motor evidence and receiver state in several reports. Four sensory cells share a limit of 1,024 steps per frame, giving 256 steps per cell per packet. The previous output description assumed 512 across all configurations. The new metadata reports the same limit the actual owner already applies.

## Proposed recording

The [plantar capture](DNNE_Native_Plantar_Feedback_2026-12-14.md) needs separate touch and cut conditions at each resolution with 16 active intervals, and plain and instrumented recordings. At the previous bytes per packet, two sets of four cases with backups would take about 32 times the combined space of the old pair. This is a planning scenario. Firing, additional contacts, admission splits and mechanical state can change the actual size.

Use the same original text and owner acknowledgements in both modes. The [block store](../tools/NativeMotorBridgeProbe/NativeFeedbackBlockStore.cs) operates only on already generated evidence. Repeated content within a case shares a compressed block. Each case is independent. Keep the previous gzip writer as the default for older protocols. Never recompress an original in place.

## Format and checks

- Large strings retain their SHA-256, number of UTF-8 bytes and number of UTF-16 code units. Small strings stay inline. Each large string references a sequence of 32-byte block digests in a file named with its full digest and the `.blocks` suffix.
- The case file `blocks.bin` begins with ASCII `DNNEBLK1`. Each record contains a 32-byte SHA-256 digest, two little-endian 32-bit lengths for raw and compressed data, then one zlib stream. Block boundaries follow the text contents. A boundary cannot split a surrogate pair.
- The independent [Python reader](../tools/feedback_blocks.py) checks lengths, unique block identities, decompression boundaries, sequence and full-string hashes, Unicode and unreferenced data. Storage is excluded from model state.
- The [PowerShell study](../tools/start-feedback-storage-window.ps1) uses both complete prior cases. Verify the original files and backup before and after, write a fresh package, check six string fixtures and ten deliberate corruptions in temporary copies, then compare all 388 decoded strings directly to the old decompressed bytes. Check the old source, binary inventories, 64 saved passes, managed runtime and resulting backup. The original status remains FAILED.
- Review exact reconstruction and space savings separately. Report the actual ratio and the projected footprint. Do not schedule the full recording on a capacity assumption. A verified archive says nothing about host or CUDA speed, firing or standing.

The storage study launches no Unity player, never drives a muscle, and has no dependency on the pending feedback timing controls. Both current managed targets compiled in Release with zero warnings or errors. Use a visible independent window. Read the result only after Paul reports its final backup and footer.

## Launch

Revision `9d5a573d2393e9965d26e89d0bc0e0592f43116a` was pushed and frozen as `feedback-storage-20261214-90f2d9`. Initial backup verified 2,524 files plus manifest. Independent interactive PowerShell task `DNNE-Feedback-Storage-fbce90643ec4` was launched. Await the final footer before opening either copy. Review `controls.json`, `storage.json`, preservation reports, managed runtime, source, binary inventory and backup. The new Unity capture remains unlaunched.
