# What reached the spinal cord on 14 December 2026

## Effect of heel input

In the [shared spinal experiment](DNNE_Shared_Spinal_Input_2026-12-14.md) the left and right medial heel fibres each fired once after a prescribed 1,200 Pa pulse lasting 0.25 ms. The two messages reached the spinal cord 2.58966944 ms after the 1,000 ms epoch. The first sampled change in cells 8 and 10 was at 2.625 ms. The largest voltage difference relative to cutting the touch input was 6.279868 mV, both with and without evoked vestibular nucleus drive.

Neither comparison showed any change in outgoing spinal or reticular spikes, measured motor membrane state or motor spikes. The no-evoked-drive condition still produced two motor spikes with the touch input cut. Counting those spikes as a touch response would give a false positive. Reversing admission order and using single-step packets reproduced the driven trial. This is a short, isolated circuit with prescribed stimulation. It does not establish a spinal reflex or rule out a response to a sustained load.

A useful next comparison is to follow original measured landing events through this same circuit with the endings connected and cut. Compare the exact spinal targets, their emitted events, the return path to the reticular formation, motor discharges and actual tendon forces. Keep background activity and connectivity fixed. There is no cause here to raise gain, change learning or inject a corrective motor command.

## What the body measured

- **Starting height.** The five passive Unity cases in `4c1b0c` preserved 355 endpoints. With the original roughly 25 mm clearance the first positive foot loads arrived at about 70 ms, or 72.5 ms for the right foot at the finer step. The proposed 45 ms recording would miss contact. Starting at the floor brought both feet under load by 10 ms. Of the first 9 or 18 samples, respectively 8 and 15 had both feet loaded. No other links carried load in those early samples. Early impulse was 27.139 and 27.220 N s. The pelvis still descended 19.45 and 19.20 cm by 250 ms in those two passive floor cases. The repeat matched. Floor placement changes the first passive endpoint and needs its own muscle equilibrium before it can replace the original drop.
- **Touch.** The [landing replay](DNNE_Plantar_Transfer_2026-12-14.md) used 203 recorded endpoints and 15 histories. With 2 mm depth and 15 mm inset, the 5 ms recording elicited 84 spikes, 78 applied contacts and 6 still queued. The 2.5 ms recording elicited 59 spikes, 51 applied and 8 queued. Spinal output was 26 and 18 events respectively, versus zero in the corresponding cuts. The 1 mm depth and 30 mm inset produced no spikes in either recording. The original drop repeated. These counts depend on the contact simulation and chosen tissue geometry. They cannot yet stand in for human sole measurements. This replay used a different circuit condition from the brief shared-input experiment above.
- **Vestibular transfer.** Four records in `6392b1` retained 540,672 steps and reproduced their final states. The two otolith inputs and two copies of one canal input caused small changes in inward calcium current and axial current. The most positive recorded remote axon voltage was about −63.573 mV. No sensory spikes were recorded through 85 ms. The repeated canal serves as a control. This study did not assess transmitter release.
- **Editor.** The 17 managed and 12 DOM fixture checks in `ea0e01` covered support estimates, zero versus missing observations, pause/reset, stale input, handoff and recovery. A live World and browser layout remain to be checked.

## Failed peer analysis

All 389 managed cases in `56aa59` passed, including the one checking delivery to cell 8 after 2.5 ms. The independent reader then stopped on its first command offset assertion. In this fixed protocol the first movement has sequence 6. Sequence 7 reads the new geometry and sequence 8 verifies it at muscle closure. The reader had expected sequence 7 as the last acknowledgement. Retain the original **FAILED** result and both copies. The [corrected reader](../tools/analyse_plantar_peer.py) requires the exact step and both inspections, plus matching effort, sample, event, contact and learning identities. The [next controls](DNNE_Feedback_Cost_2026-12-14.md) check that reader on the saved evidence before producing new records.

## Preservation

Paul reported all six final outcomes before review. The [review tool](../tools/review-avatar-contact-results-20261214.py) records the original manifest hashes, runtime, source and binary checks. Both full copies are under `D:\DNNE-build-work` and `D:\DNNE-desktop-runs\UnityWorld` by run name. The separate reviews are under `artifacts` and the latter backup root with a `-review` suffix. Counts below exclude the outer backup manifest. All original statuses were DIAGNOSTICS_COMPLETE except the failed peer.

| Run | Revision | Managed passes | Files per copy | Git files | Review manifest SHA-256 |
| --- | --- | ---: | ---: | ---: | --- |
| `editor-support-20261214-ea0e01` | `a010932caf` | 17 | 3088 | 2491 | `B34FCE7D7791807CDF364529E998236B5171B81E2FB0F0C3782D9ACB2C3F51D0` |
| `sole-start-20261214-4c1b0c` | `eb9f00bc1d` | 266 | 5436 | 2491 | `E00D0C7B06C26DB49A50BF51C425A6FC220420B09CE888D3E5E1C422C810A8F7` |
| `vestibular-transfer-20261214-6392b1` | `8f4af68707` | 139 | 3108 | 2494 | `C129099B59074C38A46849E4E2C7B10F3A59D9FEBB0FE014708E385B2B4601C3` |
| `plantar-transfer-20261214-23069f` | `6d94620e59` | 364 | 3498 | 2499 | `3E694BCFAE223C7BA95E77BA981CF989ACCB1B91B0605595C6EA452FF2D18997` |
| `shared-spinal-20261214-5201af` | `3cb4d62391` | 373 | 3115 | 2502 | `4A90271229AA06CCDE7FECC60EA7257283AC273AC76FAF6F04D1D108B8A326E9` |
| `plantar-peer-20261214-56aa59` | `6684874ea3` | 389 | 3120 | 2506 | `81B59DCD8B2B7A5D376F8FA20F6C222BC0B93A7C4C23CB022B88B34F9679014C` |
