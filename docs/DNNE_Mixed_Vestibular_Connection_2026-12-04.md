# Canal and otolith sources converging on actual receiving neurons

The existing convergence ingress already accepts several original sensory
fibres and retains a separate contact for each. Its owning connection was
restricted to canal source objects. The new candidate allows canal and otolith
owners to share that same receiving nucleus, scheduling and ingress.

## Change and preserved behaviour

`OwnedVestibularAfferentSource` is a closed adapter over the actual canal and
otolith owners. It exposes their original descriptors, complete captured state,
head receipts and neuronal observations; it does not accept arbitrary event
callbacks, synthesize spikes or convert a signal to a firing rate.

`VestibularConvergenceConnection` contains the shared receiving owner extracted
from `CanalConvergenceConnection`. The existing canal class delegates to that
implementation and retains its original typed API, frame schema and fingerprint
rules. A connection containing an otolith uses an explicit mixed-source version.
Both source types must retain the same physical head, source epoch and original
clock ownership. Different source subdivisions remain supported. Every observed
event passes through the existing distinct contact and conduction-delay path.

Shared advancement remains bounded by every fibre's known arrival horizon.
The optional observed-head endpoint policy remains unchanged. Original packets
stay retained until the receiving output is acknowledged. Invalid head batches
cannot advance either source; a later partial failure retains accepted work and
faults the connection. Existing saves cannot be silently adopted.

No neuronal, receptor, learning, mechanical or projection equation changes.
The otolith input parameters and passive fixtures are diagnostic controls, not
physiological calibration. The original native-body loop still selects its
canal-only API. This candidate does not yet add an otolith to Unity, project
mixed nucleus output into the descending circuit, or give Avatar a stand drive.

## Prospective checks

The new 17 cases cover mixed-source attachment, original event delivery to
actual receiving contacts, quiet progress, source horizons, output retries,
partition/order invariance, contradictory heads, partial mechanical/admission
failure, external advancement and protected saves/identities.

Six of those cases execute the original canal owner alongside the revised
canal facade. They require exact fingerprints, typed head/neuronal receipts,
published canonical frames, captured source status, final source state and
receiving membrane/receptor diagnostics across both scheduling policies,
packet partitioning and quiet/firing passive fixtures. The reference is the
original Git source at `dd7ec7a`, with only its class name adapted and its
unchanged record declarations shared. Its source SHA256 is
`C74F642AFEF10841DD3978812D4B04BA0D148CDE8A4C2A92723F83B458074D03`.
The study verifies that exact adaptation without invoking Git inside the frozen
test window.

Another 244 retained cases cover the source components, convergence ingress,
existing nucleus/projection/recipient, reticulospinal/motor and native bridge
ownership. The runner requires all 261 exact method cases, source preservation,
binary/runtime identities and a verified D: backup. Its native bridge controls
use their existing test peers; no Unity physics or live brain is launched.

Authoring builds of the full test project and native bridge host passed with
zero warnings/errors. Python/PowerShell syntax, the 261-case static inventory,
and the exact original reference adaptation are checked. These are not test
execution or demonstrated mixed physiological control.

## Handoff

The study tools are `tools/vestibular_convergence_study.py` and
`tools/start-vestibular-convergence-window.ps1`. They are prepared, not frozen
or launched. Paul has now reported the source component `407464` complete;
its 138 cases, exact saved analysis, both full copies, archived source,
binaries/runtime and five-file D:-backed review have been verified.

Next prepare a fresh committed package, verify its initial D: backup and
launch its frozen PowerShell runner visibly, with no live monitoring.
Only saved Unity feedback reanalysis `91eb8e` remains pending and untouched.
Original `260ae9` remains FAILED. No mixed-source window has launched yet.

After these controls, the required work is independent coupled input accuracy,
anatomical/calibrated sensory choices and explicit mixed-source projection into
the existing descending/native motor owners. Standing still requires postural
neuronal drive, appropriate multi-joint muscle recruitment and observed causal
corrections under disturbance; component delivery does not establish that.

## Launch checkpoint

Pushed candidate `ad13b84` was frozen in
`D:/DNNE-build-work/vestibular-convergence-20261204-bfd603`. Working and frozen
preflights passed without executing tests/models. The initial D: backup verified
2,433 files plus manifest at
`D:/DNNE-desktop-runs/UnityWorld/vestibular-convergence-20261204-bfd603`.

Independent visible task `DNNE-Vestibular-Convergence-e2e0bfb4404a` started
successfully. No postlaunch process, status, log or result was inspected.
This mixed-source suite and saved Unity reanalysis `91eb8e` are now the two
outstanding completion reports. Wait for Paul's final footer before reviewing
either outcome. The goal remains active and incomplete.

## Completed component review and evening stop

Paul reported the final `bfd603` footer. All 261 exact cases passed: 17 new
mixed/reference controls and 244 retained cases, including six comparisons
against the preserved original canal owner. The frozen TRX reader reproduced
the saved analysis exactly; no model or test was rerun for review.

Both 3,020-file copies (142,100,177 bytes each),
all 2,427 archived Git files, executed binaries and managed
runtime identities were verified. Manifest:
`127B9BDC8794176D36F4A03FA67DC639ACB19EED18F49AFE033C8549E6A7D469`.
The five-file review plus manifest is D:-verified under
`D:/DNNE-desktop-runs/UnityWorld/vestibular-convergence-20261204-bfd603-review`.

These checks support mixed-source delivery and retained original canal
behaviour in the declared fixtures. Physiological firing, independent coupled
accuracy, mixed native integration and standing remain unqualified.

Paul requested the evening checkpoint and stop. No further experiment was
launched. The outgoing mixed nucleus-to-descending adapter was inspected only;
no further implementation was made. See the evening checkpoint for the
remaining window identity uncertainty and next steps.
