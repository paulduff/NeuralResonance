# Measured head input to the existing otolith and sensory cell

The current detailed Unity feedback experiment supplies two canal sources. It
does not connect the existing gravity/linear-acceleration mechanism to its
sensory cells. This optional component closes that source-side gap; it is not
selected by the native feedback loop or by the editor yet.

## Implementation and retained assumptions

`AvatarOtolithAfferentInput` composes the existing skull measurements,
`AvatarVestibularBundleInput` reduced otolith mechanics, actual joint hair-cell,
cleft, calyx and axon dynamics, and the original event observer/packet source.
World gravity minus acceleration is resolved in the measured skull frame.
Both original head endpoints and the supplied complete initial neuronal state
are retained. No neuron is evaluated during attachment, no initial equilibrium
is fitted, and no spike rate or corrective muscle command is fabricated.

The original reduced otolith has an 80 ms relaxation. Its previous physical
input is held over each interval; the previous projected displacement is then
held over the contained sensory steps. This declared approximation and delay
need a later continuous-input accuracy comparison. The historically named
`AvatarCanalAfferentClock` supplies checked integer clock subdivisions only.
Every projection coefficient and offset must be explicitly supplied with its
provenance; there is no newly chosen physiological default.

The component owns skull and mechanical state, preserves original sensory
time/event identities, applies packet backpressure and requires acknowledged
source intervals before accepting another physical endpoint. Invalid inputs
leave the accepted prefix alone. A failure after partial acceptance retains
the actual skull, mechanical and neuronal state and faults that epoch.

No existing biological equation, learning rule, body geometry, native player,
live selection or old save changes. The only existing test edit exposes the
unchanged `CanalAfferentInputTests.Model` fixture to the new tests.

## Prospective validation

Twenty new cases cover original-state preservation, signed tilt, translation,
invalid attachments, input availability, held-input delay, packet retry and
partition invariance, thread ownership, external advancement, and failures
after accepted mechanical/neuronal work. One case drives the existing active
sensory equations both through the connection and directly with the same
displacement, requiring identical complete state and a differing MET charge
from the zero-displacement control. This establishes wiring equivalence only.

The membrane fixtures and projection gains are declared diagnostic values,
not fitted anatomy or demonstrated afferent physiology. The packet-event
controls use the existing passive membrane fixture. The active cell check
does not require or claim physiological firing.

The study also retains 118 existing skull, mechanics, bundle, canal-source,
event-observer and ingress cases: 138 exact cases in all. The runner checks
the full method multiplicity in the saved TRX, preserves source/binary/runtime
identities and verifies a D: backup. All tests run in an independent visible
PowerShell window, without live monitoring. No Unity or live brain is launched.

The authoring build passed with zero warnings/errors. Python and PowerShell
syntax and static case inventory are reviewed separately from execution.
At this checkpoint the new study is not launched and no new test has run.

## Outstanding integration

After the component outcome is reviewed, independently compare the measured
input and held mechanical/cellular trajectories, then connect the observed
otolith source to actual receiving neurons while retaining canal ownership.
Current canal convergence is typed to its canal source; this component alone
does not modify that connection. Anatomical projection calibration, native
gravity feedback, appropriate recruitment and Avatar standing remain open.

Saved Unity reanalysis `native-feedback-reanalysis-20261204-91eb8e` is the
only completion report pending at this preparation checkpoint. It has not
been monitored. Original `native-active-feedback-20261204-260ae9` stays FAILED.

## Launch checkpoint

Candidate `aa94db3` was committed and pushed. Working and frozen preflights
passed without executing a model or test. Initial backup verified 2,424 files
plus manifest at `D:/DNNE-desktop-runs/UnityWorld/otolith-afferent-20261204-407464`.
The independent visible PowerShell task `DNNE-Otolith-Afferent-1be346f0e9f6`
was started successfully for
`D:/DNNE-build-work/otolith-afferent-20261204-407464`.

No postlaunch process, status, log or result was inspected. The new component
study and saved feedback reanalysis `91eb8e` are the two outstanding completion
reports. Wait for Paul's final footer before inspecting either outcome.

## Completed source-component review

Paul reported the final completion footer. All 138 cases passed: 20 new
otolith/source controls and 118 retained regressions, with exact saved method
multiplicities. The frozen saved-analysis reader reproduced `analysis.json`
exactly without executing a model or test again.

Both complete copies were verified: 3,011 files and
141,527,852 bytes each, plus their common manifest
`050F00D57F4CF071DDD7912E7EB95A1CF60D0D4EFBBCF8FAA66956A0EACAC737`. All 2,419 archived Git files,
executed binaries and selected runtime identities were checked. The five-file
review plus manifest is preserved and D:-verified at
`D:/DNNE-desktop-runs/UnityWorld/otolith-afferent-20261204-407464-review`.

This supports the declared measured gravity/acceleration input, unchanged
initial state, actual sensory equation input and event/packet ownership within
the tested fixtures. It does not establish physiological otolith firing,
continuous-input accuracy, native integration or Avatar standing. No claim is
made that diagnostic gains are anatomically calibrated.

The source component is ready for the prepared mixed canal/otolith receiving
tests. Only saved Unity reanalysis `91eb8e` still awaits a completion report;
it remains unmonitored.
