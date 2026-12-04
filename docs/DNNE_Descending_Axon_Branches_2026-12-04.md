# Declared descending axon branches

Preparing the actual Unity feedback driver exposed a structural restriction:
the isolated reticular branch declared one primary output per source cell and
limited a motor pool to 256 cells. The preserved left and right tibialis-anterior
populations contain 147 slow units each. Connecting all 294 individually owned
units must not silently omit units, replace the original parameter rows, or treat
one motor cell as an entire muscle population.

The optional declaration now retains every original primary contact and allows
additional named boutons on existing source axons. Only an actual source-cell
firing enters the emission path. Each additional bouton receives the same firing
time and original transmitter through the existing emitter, with a distinct
persistence/contact identity and its own release state. No already emitted
packet is copied into a fictitious motor spike. Receiving receptors still
integrate their own conductance and the motor cells make their own firing
decisions. The biological equations and learning rules are unchanged.

The original primary descriptor, default fingerprint and default behavior remain
intact. Complete contact descriptors expose the added boutons explicitly; the
motor branch rejects missing or mismatched recipients before input is admitted.
An explicit population-capacity argument allows the intended larger population;
the default remains 256, with a hard 4,096-cell/4,096-contact owner bound. Capacity
is configuration, not a physiological claim or a performance result.

Actual firing count remains one per fired neuron. Output message count may now
include several synaptic contact events from that firing; these counts must not
be interpreted as extra neuronal action potentials. The optional anatomy is
restricted to fresh isolated diagnostic populations, with a distinct topology
fingerprint. No live host, editor, saved brain or pending frozen study selects it.

## Prospective checks

Six controls are added to the combined feedback runner:

1. Preserve the old primary declaration/fingerprint when no branches are given;
   make explicit branch order canonical and detach all caller-owned collections.
2. Reject absent sources, duplicate boutons, repeated primary contacts and
   ambiguous target names.
3. Under identical prescribed input, run actual reticular neurons and require
   exactly unchanged cell states and primary event contents (excluding only
   independently generated message IDs). Every additional event must correspond
   to the same source firing and its declared distinct bouton.
4. Deliver those original events to separate receptor/motor cells with no target
   rewriting, retaining source frames, packet receipts and motor state.
5. Reject a missing collateral recipient before the source can run.
6. Construct all 294 distinct motor owners and their complete 256-primary plus
   38-collateral declaration, requiring explicit capacity. This last control
   verifies connection/initialization only; it does not evolve all 294 cells or
   qualify anatomical recruitment.

Both source and test assemblies compile with zero warnings/errors. The corrected
feedback candidate totals 415 cases. Execution belongs to an independent visible
PowerShell window, with no live monitoring. The frozen `ac5cba` failure remains
unchanged and separately reviewed.

The identical-source-activity check holds the input fixed. In a recurrent closed
circuit, additional real contacts can change subsequent input and neuronal
activity; no identical whole-circuit trajectory is promised after changing its
anatomy. The existing diagnostic spinal recipient also receives the declared
reticular projection. This reduction remains explicit and requires physiological
calibration before live promotion.

Next integration must bind each preserved slow-unit parameter row to its own
actual motor identity and retain the named native muscle paths. The existing
active hair/cleft/calyx/cable states, observed head samples and original sensory
clocks must be used. Anatomical mapping, independent coupled accuracy, effective
recruitment, actual Unity feedback and standing remain open. This change removes
a connection restriction; it does not implement a standing intention.

## Corrected combined launch

Frozen pushed revision `1b6689f` was launched as
`D:/DNNE-build-work/native-feedback-20261204-6d9bfa`, task
`DNNE-Native-Feedback-fb710eccf0d2`. Both data-only preflights passed and the
initial D: copy verified 2,390 files plus manifest. The window runs all 415
controls and their saved-evidence analyses. No postlaunch status, process, log
or result was inspected. Exactly one operator completion report is pending.
Original `ac5cba` and its FAILED status remain preserved.
