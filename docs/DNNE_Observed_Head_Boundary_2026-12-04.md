# Sensory nucleus publication at the observed body boundary

## Why the complete loop needs this join

ArticulatedCanalNativeStudy already carries actual native head observations into
the canal, sensory cell and nucleus, but applies prescribed tendon forces.
RecurrentMotorBodyConnection carries original recurrent motor output into
Avatar muscles and a mechanical body, but currently receives a prescribed
upstream fixture. Its source must not advance past its actual pending body
endpoint. The two paths are not yet a complete feedback loop.

CanalConvergenceConnection can legitimately evolve the receiving nucleus to
the earliest known sensory time plus remaining conduction delay. For example,
the existing control has a head endpoint at 1000.25 ms, a 0.25 ms conduction
delay and a 0.0625 ms nucleus grid. Its historical strict known-input horizon
permits ticks through 1000.4375 ms. That is useful lookahead, not an error or
proof of future physical observation. The new body join instead requires a
source frame no later than the observed body endpoint.

## Explicit optional schedule

The new CanalReceiverTimePolicy.ObservedHeadEndpoint retains the old strict
afferent-horizon condition and adds an inclusive upper limit obtained directly
from the common PhysicalSampleClock and the actual owned head observation.
The original tick number, epoch, step, event timestamps and conduction delay
remain unchanged. Queued later arrivals are retained for a subsequent body
interval; no event is shifted or re-created. Later observed heads allow the
same neuron to continue on its original grid without resetting its state.

The default KnownAfferentHorizon preserves the original fingerprint expression,
output schema and computation. The optional policy has a distinct fingerprint
and records ReceiverTimePolicy and ObservedHeadThroughMs in its evidence.
The outgoing CanalNucleusProjection continues to require all recipient
acknowledgements before releasing original sensory/nucleus output.

No sensory membrane, synaptic, neuronal or learning equation changes. Existing
projection test helpers gain internal visibility and optional policy/threshold
parameters; their defaults and existing test methods remain unchanged.

## Prospective qualification

The independent visible PowerShell study requires exactly 68 cases: six new
boundary controls and 62 existing convergence, ingress, projection and manifest
regressions. It retains both original and bounded output, verifies the common
receiver prefix, and follows two original observed events across three head
intervals until the original contacts receive them after the unchanged 0.25 ms
delay. It also checks unchanged peripheral state, replay barriers, all outgoing
receipts and rejection of an unknown policy.

The event controls use an existing passive analytic sensory fixture. Its
electrical threshold crossings are not physiologically calibrated afferent
firing. Cross-execution prefix comparison excludes only newly allocated
outbound message IDs; both original executions are retained. Within each
execution, original event/contact identities and complete delivered payloads
remain checked. Numerical tolerance is zero for the shared receiver prefix.

This candidate is not yet selected by a native feedback-loop driver. The full
join must construct peripheral, receiving, recurrent, motor and muscle owners
at the same actual passive-attachment epoch; use the actual head observations;
consume and acknowledge every peripheral interval; and retain every original
recipient/body receipt. It must not replace missing afferent activity with a
manufactured firing rate. Otolith, proprioceptive and contact feedback and
calibrated postural drive also remain requirements for standing.

## Author checkpoint

The test assembly compiles with zero warnings/errors. No tests/models ran
inline. The 0a23db motor/body study remains pending and was not inspected.
This independent timing study has not yet been frozen/launched. The goal
remains active/incomplete; no physiology, native feedback or standing claim.

## Frozen launch

The test assembly compiled with zero warnings/errors; Python/PowerShell syntax
and exact 68-case inventory passed. No tests/models ran inline. Revision
c0d4a43 is pushed and frozen in
`D:/DNNE-build-work/canal-boundary-20261204-3015e5`. Both data-only preflights
passed. Initial D: source/backup inventories contain 2,367 files plus manifest
and were verified before launching interactive task
`DNNE-Canal-Boundary-7f7222d95394`.

Two completion reports are pending: 0a23db and 3015e5. No postlaunch process,
status, log or result was inspected for either. The source/runs are independent;
the new timing check does not depend on pending motor/body outcomes. Wait for
Paul's final footers. Goal active/incomplete.
