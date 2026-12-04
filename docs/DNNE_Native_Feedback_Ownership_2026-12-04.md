# Native feedback ownership, 4 December 2026

The two prerequisite studies are complete and have been reported by Paul.
The observed-head study `3015e5` passed all 68 controls: the bounded receiver
retained the original neuronal prefix and both delayed events, with their
original 0.25 ms contact delay. Its default conduction-lookahead policy remains
unchanged. The motor/body study `0a23db` passed all 285 controls and delivered
original motor emissions through actual axons and muscle units to an analytic
body. Retries retained exactly the same physiological state.

The motor result does not demonstrate useful control. Both quiet and driven
conditions emitted two motor spikes. Maximum active force increased from
0.0195042474 N to 0.0203576338 N; the two final angle changes relative to quiet
were only about 2.58e-12 and 2.28e-12 radians. The upstream drive was prescribed,
and each muscle had one reference slow unit. Quiet activity remains recorded.
Original saved accounting is reproduced without rerunning a model; separate
review records and their D: copies retain the frozen evidence identities.

## New isolated composition

`NativeCanalMotorLoop` joins the existing acknowledged native body/head adapter,
original canal/sensory cells, shared vestibular nucleus, recurrent reticular and
spinal circuit, detailed motor cells, axons and muscles. It attaches all owners
at the same actual passive body endpoint. It starts paused and requires an
explicit resume. No standing intention, sensory spike, motor command, force,
missing source interval or reset is manufactured by this composition.

One physical interval may contain many sensory packets. Motor completeness can
legitimately advance through conduction lookahead before all those packets have
been processed. The revised motor/body owner therefore supports an explicit
deferred closure: it drains original neuronal output and body receipts while
keeping the current physical interval open. Only the final sensory packet may
request closure. A repeated publication returns the same retained evidence;
another body step waits for acknowledgment. Lost native replies fault and pause
the loop without resending an uncertain command. The retained prefix is for
diagnosis, not a durable restart journal.

Small read-only binding hooks expose original identities, clocks, packet
capacity and owner references. The Avatar source gains only its packet-capacity
property; biological equations, delays, learning rules, original test methods
and Unity sources are unchanged. Recurrent motor/body evidence is explicitly
version 2 because its closure request is now recorded. This is optional probe
code; neither the live host nor editor selects it yet.

## Prospective qualification

`native_feedback_study.py` and `start-native-feedback-window.ps1` freeze a clean,
pushed revision and the two separately reviewed prerequisites. They run 408
cases in one independent visible PowerShell window, followed by saved-evidence
accounting. No live monitoring. All prior assertions remain in the combined
inventory; prior motor/body and head-boundary analyses are saved separately.

| Scope | New cases |
| --- | ---: |
| Defer body closure, preserve retry policy, pause between packets, reject previously admitted source | 4 |
| Actual managed adapter attachment, complete packet delivery, foreign owner rejection, timing-policy rejection, pause/resume, lost native reply | 6 |

The new integration fixture uses the existing explicit protocol peer, whose
motion is prescribed rather than computed by Unity. It has two passive analytic
sensory controls, 38 declared motor/one-unit muscle paths, and a reference muscle
geometry that is **not** anatomical calibration. Two physical feedback intervals
produce eight publications and 64 original sensory steps. The analyzer checks
native reply/head identity, original packet receipts, motor batch delivery and
closure after every last sensory packet. The quiet fixture does not require or
claim sensory firing. The older driven motor/body controls remain included.

Author compilation passes with zero warnings and errors. Execution of the new
controls is still required. Once reviewed, a separate actual Unity run must use
the preserved active sensory model and declared muscle anatomy, retain quiet,
disconnected and perturbation controls, and assess actual neuronal recruitment.
This ownership check alone qualifies neither coupled numerical accuracy nor
physiology, balance, recovery or standing. Standing intention and effective
postural control must be implemented in DNNE, with Avatar supplying the body
and sensory feedback.

## Launch checkpoint

Frozen revision `6fef573` is pushed. Package
`D:/DNNE-build-work/native-feedback-20261204-ac5cba` passed both working and
frozen data-only preflights; 2,383 files plus manifest were verified in its
initial `D:/DNNE-desktop-runs/UnityWorld/native-feedback-20261204-ac5cba` backup.
Independent visible task `DNNE-Native-Feedback-eed14c2f8812` was launched. No
postlaunch process, status, log or result was inspected. Exactly one completion
report is pending. Compilation and launch do not establish passing controls.
Both earlier studies are reviewed, with their three/four-file reviews D: verified.

## Completed failure review and corrected candidate

Paul reported `ac5cba` complete with FAILED. Its two 2,983-file copies, frozen Git
archive, binaries and runtime identities verified. 407 of 408 tests passed. The
single failing test enabled the peer's unconditional lost-reply flag before
`PublishNext`. The plant first checks its current geometry with an `inspect`
command, so that reply was lost before any new physical step. The test expected
the step count to increase to two. This is a fault-injection setup error; the
original run remains FAILED and its complete analyzer did not execute.

The corrected test drops only a completed `step` reply and keeps the expected
physical step count at two. A separate new test retains the lost pre-step
inspection, requiring one physical step including the passive prelude. Both
require fault/pause without another command and preserve all source state.
Neither changes runtime safety behavior or relaxes a bound. Their actual
command sequences and retained failure states will be saved independently.

Limited saved-prefix review verified eight successful frame hashes, two
feedback intervals and 64 original sensory steps. It did not override the failed
test guard or claim the unexecuted full analysis passed. The three-file review
is separately preserved and D:-verified.

The next candidate combines these controls with the optional axon-bouton work
described in `DNNE_Descending_Axon_Branches_2026-12-04.md`: 415 cases, comprising
17 new owner/arbor controls and 398 retained regressions. No new run is launched
at this authoring checkpoint.

## Corrected combined launch

Frozen pushed revision `1b6689f` was launched as
`D:/DNNE-build-work/native-feedback-20261204-6d9bfa`, task
`DNNE-Native-Feedback-fb710eccf0d2`. Both data-only preflights passed and the
initial D: copy verified 2,390 files plus manifest. The window runs all 415
controls and their saved-evidence analyses. No postlaunch status, process, log
or result was inspected. Exactly one operator completion report is pending.
Original `ac5cba` and its FAILED status remain preserved.
