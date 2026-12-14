# DNNE / Unity standing observation — 12 October 2026

The original observation is recorded below. The [14 December revision](DNNE_Standing_Motor_Window_2026-12-14.md)
keeps the previous standing calculation for comparison and requires motor evidence inside the final ten seconds.

The isolated physical body passed all 19 bidirectional axes and 40 independent
native-coordinate samples on revision `550a4db`. The next rung observes actual
DNNE output with the unanchored Unity body on the same flat floor. This is a
bounded commissioning observation, not a claim of learned standing or a long
training curriculum.

Launch `tools/start-unity-standing-window.ps1` with the newly built player. Its
independent visible PowerShell window first repeats the full isolated mechanical
qualification. It refuses the live trial if that prerequisite or DNNE service
health fails. Before any Unity sensory traffic, it saves read-only motor/timing
telemetry and a coordinator network export, and verifies their D: copies. The
export endpoint briefly quiesces/resumes the coordinator. It does not export
every service's neuron/synapse state and is not described as a complete brain
checkpoint. No restart, network import or brain reset is requested.

The visible Unity player starts **paused**, acquires the exclusive world lease,
and drains legacy WorldSim sensory traffic for ten seconds. Fresh motor ticks and
lease acknowledgments are required before Play is enabled. The operator presses
Play to begin the default 30 simulation seconds. The default preview remains
paused/disconnected unless this explicitly selected trial mode is used. CIV is
independent. DNNE remains the brain, Avatar the body/nervous system, and Unity the
environment.

No host chooses a standing action, injects fixed motor recruitment, anchors the
pelvis, teleports the active body, adds balancing forces, resets an episode or
plays an animation. The physical plant consumes the same confidence-gated DNNE
motor telemetry, canonical spinal population and bounded actuators as the
ordinary preview. Natural physical, retinal and contact feedback reaches the
existing input APIs. Normal neuronal plasticity remains possible; this trial
does not change the motor-training flag or explicitly freeze learning.

At 100 Hz, measurements record upright fraction, pelvis height, foot and other
support, dynamic support margin, joint-limit violation, authorized motor ticks and
actual lower-limb actuation. Five-Hz JSONL traces retain raw observed motor output,
the command actually applied, its age, body-request duration and physical frames.
Admission/generated-spike counters are distinct from deferred neuronal delivery;
`sensoryDeliveryVerified` remains false. Coordinator/timing exports before/after
support later diagnosis without fabricating proof of receptor delivery or learning.

The predeclared quiet-standing sample criteria are:

- Upright fraction at least 0.85 and pelvis height at least 70% of its initial height.
- Each foot supports at least 10% of body weight, with their combined load at least 70%.
- Other support carries at most 5% of body weight.
- Dynamic support margin is nonnegative and joint-limit violation stays below 0.05 rad.

The standing criterion additionally requires ten continuous qualifying seconds
at the end, no larger limit violation during the trial, at least two authorized
motor ticks and some actually applied neural lower-body actuation. Passive support
alone cannot satisfy it. These are engineering acceptance bounds, not anatomical
or biological calibration. Natural weight transfer is reported if supported
standing accumulates at least 0.5 seconds with each foot carrying 60% of foot load.
There is no commanded weight-shift sequence. `learnedStandingAssessed` and
`walkingAssessed` remain false even when these short measured criteria pass.

The integration checks require a completed finite run, fresh motor packets during
the trial, accepted body frames that generated receptor spikes, accepted retinal
frames, and an acknowledged lease release with the final world paused. Confidence
rejection or zero neural actuation may produce a completed integration observation
with a failed standing criterion. Lost motor/lease freshness, non-finite physics,
180 seconds of wall time after starting, or operator closure stops the observation.
Waiting for Play is limited to 20 minutes; the PowerShell window has an independent
25-minute overall bound.

At completion, outstanding sensory requests drain, the world pauses/disconnects,
and its final view stays visible. The script saves reports, traces, coordinator
exports, mechanical prerequisite files, logs and SHA-verified D: backups. It
prints FINISHED for completed integration regardless of standing quality, which
is printed separately. The user reports completion; no live agent monitoring is
needed. The original runtime result was reviewed before committing its checkpoint.

## Canonical muscle and recovery observation

The later `-Muscles` launcher switch explicitly chooses the measured physical
plant with 38 original Avatar muscles; omission retains the earlier simplified
joint-torque baseline. Recruitment, activation/fatigue and strength remain canonical
and nominal. Successful isolated triple-capacity pool diagnostics do not enter
this live baseline. `trial-configuration.json` records the selected mode, player
and assembly SHA-256 hashes, duration and recovery bounds and is verified on D:
before connection. The final muscle capture check requires 38 unique identities
in every saved body trace sample.

The next observation lasts 60 simulation seconds and continues after falling.
Recovery is measured at 100 Hz, independently from the original whole-run standing
criterion. A fall is upright fraction below 0.3 or pelvis height below 40% of its
initial height. Recovery requires ten continuous seconds meeting all per-sample
standing support/height/upright/local-limit bounds, at least two distinct authorized
motor ticks and observed neural leg actuation during that supported interval.
Earlier neural action cannot qualify passive support after a fall. First fall and
first completed recovery times, fall/recovery counts and post-fall actuation/ticks
are saved. The final recovery criterion also requires a valid supported neural
standing interval at completion. Historical limit strikes do not invalidate later
local recovery, while non-finite physics invalidates the result. No observed fall
means recovery was not tested. Nothing in these measurements commands the body.

This is a bounded DNNE/body integration and recovery observation. It does not
promise learned recovery: the original Unity migration still omits four axial
muscles and crouch/sit/lie decoder transitions. Reports retain the distinction
between observed behavior, API admission and verified neuronal sensory delivery.
The Unity view starts paused, waits for operator Play and stays open paused after
completion. No brain restart/reset/import or live agent monitoring is requested.

## Balance feedback and saved motor evidence

The first canonical-muscle live run fell at 1.50 seconds and did not recover.
Its margin-only balance encoding returned zero for most fallen samples supported
by the floor. The repaired encoding uses Avatar's original phase/tilt/margin
function: fallen remains error one regardless of a positive contact support
margin. Raw physical fields are retained; the simpler Unity phase classifier has
no instability timer or control allowance. The unchanged 60-second observation
retests this feedback with the existing brain state and muscle plant.

`motor-telemetry.jsonl` saves full advancing valid responses from the existing
motor polling loop. Each record contains `physicsStep`, `realtimeSeconds`,
`running` and `responseJson`; deserialize that last string to inspect DNNE's
evidence, posture channels and recovery latch. Paused pre-trial responses may
appear, so use `running` and physics step to select the active observation.
No extra polling or agent monitoring is required. Motor evidence and API acceptance
still do not prove causal recovery or complete sensory delivery.

## Completed corrected-feedback observation

Run `unity-standing-20261012-160513-8ed073` completed 60.01 simulation seconds
with finite physics and passed integration checks. It fell at 1.41 seconds,
accumulated 0.77 seconds of standing, and did not recover. All 279 captured fallen
samples now report physical balance error one. All 286 saved body frames passed
offline validation/transduction without projection or missing muscle identities.
After falling, neural leg actuation continued for 5,277 physics steps, using 404
distinct authorized motor ticks. Correct encoding alone did not restore recovery.

The saved motor journal contains 455 advancing responses marked `running=true`.
None reports an active righting latch. Rounded afferent righting drive reached
0.804, but descending drive reached only 0.030, below the 0.040 trigger floor.
The logged population balance-error estimate remained 0.000. That estimate is
computed from mean vestibular, vermis and spinal firing; it is a different
quantity from Avatar's measured physical balance error. These observations
identify weak descending righting output, without proving its cause.

The post-trial transport snapshot reports limits of six source spikes per service
and 160 total per tick, with 4,641 budget drops among 4,719 drained spikes on that
single tick. Fanout means dispatched counts cannot be subtracted as source counts.
The bounded routing trace covers ticks 6,994,398–6,994,459; the active motor journal
covers 6,992,869–6,994,354. They do not overlap. Low-index routes in that export
are evidence about the post-trial window, not the actual falling interval.
Code inspection confirms that FIFO prefix selection favors low-index neurons
under saturation. Whether those omissions caused this fall remains unverified.
`tools/analyse-unity-recovery.py` records these ranges and evidence limitations
in `trace-analysis.json`, preserving the original captures.

## Prepared higher transport allowance

This records the 12 October preparation. The 19 October startup attempt below
showed that `headless` is unsuitable for this live-body comparison. Use the new
`-BrainProfile embodied` setting for the higher spike allowance with stable timing.

The operator requested a higher allowance for this desktop, then explicitly
requested code preparation without another run. The optional launcher argument
`-BrainProfile headless` selects the existing profile with 24 source spikes per
service and 1,536 total per tick. The Unity player still opens visibly and paused;
the profile name refers to DNNE runtime settings. Omitting the argument preserves
the current profile. No default application settings are changed.

When this future window runs, it records the original profile and automatic policy,
temporarily disables automatic profile selection, and applies the requested
profile with `RestartSimulation=false`. It saves the acknowledged settings and
restores the original automatic-policy enabled flag in `finally`, including caught
failures. Forced window termination cannot guarantee that restoration. The selected
performance profile itself remains applied. This profile also changes concurrency,
timeouts and snapshot cadence, so the comparison is not a transport-only ablation.

`transport-telemetry.jsonl` samples before/after the trial and approximately every
five simulation seconds from the existing independent PowerShell progress loop.
It records configured caps and effective caps, backpressure, queue errors and
delivery latency from coordinator diagnostics. Counters describe a single tick,
not cumulative trial totals; profile and state reads are adjacent, not atomic.
Admission still does not prove end-to-end sensory delivery. No live agent
monitoring is required. No new trial or profile change was made on 12 October
after this preparation. DNNE and the editor were gracefully shut down at the
operator's request; the checkpoint and final persisted synapses were verified on D:.

## 19 October restart and transport-profile correction

Before restart, all 239 local persisted synapse files matched the verified shutdown
backup. The previous Unity player and managed assembly hashes also matched. DNNE
started with 119 healthy service types and the editor paused. The initial attempt,
`unity-standing-20261019-064354-e2e4a3`, passed all 19 mechanical axes and 40 native
samples, but stopped before operator Play: zero physics steps and body frames.
Its report states that motor telemetry or lease readiness was not established.
This is a commissioning failure, not a standing/recovery result or evidence that
muscles were absent. The launcher now surfaces that report error before checking
muscle captures from an incomplete observation.

The prepared `headless` profile changes more than spike capacity. Its RPC
concurrency of 72 also controls the tick scheduler's participant budget: up to
144 instances during warmup and 216 afterward at zero pressure, versus stable's
20/30. A saved post-failure sample has 144 active instances, a 2.05-second tick,
2.04-second median and 4.16-second 95th percentile. Unity's existing motor-freshness
limit is 1.25 seconds; the journal contains sparse advancing motor packets while
paused. The broader scheduling change makes this an unsuitable way to isolate
the intended transport comparison. The saved timing is not a proof that spike
capacity alone caused the delay.

The new explicit `embodied` profile derives from `stable`, changing only its name
and source-spike limits to 24 per service and 1,536 total per tick. RPC concurrency
remains 10, dispatch concurrency 32, snapshot cadence 12 ticks, and all timeouts,
query cadence and direct-step settings remain stable's values. The default profile
is unchanged. Existing live switching uses `RestartSimulation=false`; automatic
profile selection is temporarily pinned by the observation window as before.
No body, neural decoder, sensory encoding or freshness threshold is changed.

All 53 focused profile, actual scheduler and standing-measurement tests pass.
Regression coverage checks the complete non-spike settings and actual selected
instances during both warmup and normal operation. Current synapses and coordinator
state were gracefully saved and SHA-verified on D: before restarting the rebuilt
coordinator. The earlier shutdown backup remains intact. Transient neuron state
is not fully checkpointed; this is a fresh process startup using persisted synapses.
The next 60-second comparison uses the same Unity body, starts paused, and runs
in an independent visible PowerShell window. Recovery quality remains unassessed.

## Cold-start motor readiness

The first `embodied` startup guard also refused to open Unity. Its 62 valid HTTP
responses spanned only ticks 2–16 in 60 seconds, with no qualifying fresh sequence.
The coordinator's configured warmup lasts through tick 80. The guard had started
timing immediately after service liveness passed at tick two and expired during
that warmup. Extending the body freshness limit would not address this distinction.

The same running brain subsequently reached tick 7,808 with 30 active instances,
24/1,536 effective source-spike caps, a 30.32 ms tick, 33.88 ms median and 57.98 ms
95th percentile in its retained timing window. Four sampled motor requests took
11–50 ms. These are later startup observations, not whole-trial timings or proof
of recovery. They show that a fresh process must be allowed to warm up before
judging sustained motor cadence. No further brain restart is needed for this retry.

`tools/wait-dnne-motor-ready.ps1` now gates every observation before connection.
It allows up to ten minutes, waits beyond the configured warmup tick (81 by
default), then requires ten advancing motor intervals with both request duration
and inter-advance gaps at most one second. Repeated cached ticks do not count.
Errors, stale gaps, slow requests and tick rollback reset the sequence. The body
retains its existing 1.25-second freshness limit. `motor-readiness.json` records
the threshold, actual samples and elapsed time; the independent PowerShell window
prints warmup progress. A timeout still prevents Unity from opening and restores
the original automatic profile policy through the launcher's existing `finally`.

Six offline readiness regression scenarios pass under Windows PowerShell 5.1.
They cover warmup followed by fresh ticks, cached ticks, a stale gap, a slow
request, tick rollback and slow cold-start ticks. The original failed startup
captures and brain backups remain unchanged. Only the launcher/guard changes
in this correction; neuronal, body and transport code are unchanged.

## Completed higher-capacity comparison

Run `unity-standing-20261019-071224-50cdeb` finished successfully with finite
physics, operator Play, fresh motor observations and passed integration checks.
It ran for 60.01 simulation seconds, fell at 1.44 seconds, accumulated 0.86 seconds
of supported standing and did not recover. After falling there were 5,381 leg
actuation steps using 415 distinct authorized motor ticks. The world ended paused,
disconnected and with its lease released. This did not qualify standing or recovery.

The corrected readiness guard passed ten advancing intervals in 1.52 seconds on
the existing warm brain. All 11 sparse in-trial transport samples report the
`embodied` profile, 24 per-service and 1,536 total effective caps, and 30 selected
instances. Sampled tick duration ranges from 22.44 to 51.05 ms (median 36.64 ms),
with no sampled dispatch errors or queue spike drops. Source-budget drops still
occur. These are individual sampled ticks, not cumulative delivery totals or
proof of complete sensory delivery. The body admitted 426 frames, generating
54,835 receptor spikes; 691 retinal frames were admitted, with no body/contact
rejections. All 286 saved physical frames validate/transduce without projection,
pressure mismatch or missing muscle identities. All 279 fallen samples encode
physical balance error one. Initial muscle fatigue remained below 0.00081.

The motor journal contains 461 advancing responses while running. The maximum
rounded afferent righting drive is 0.795; descending drive reaches 0.391 and is
at least 0.040 in 412 responses. This contrasts with the earlier run's 0.030 peak,
but a single comparison across a process restart is not proof of causation.
The emergency latch is never active and population balance error is 0.000 in all
461 responses. In 410 post-fall responses, the bilateral combined righting drive
is at least 0.041, conservatively above the 0.040 floor despite log rounding.
The separate population-error requirement of 0.400 is therefore a verified closed
entry condition in those samples. This does not demonstrate that changing it
would achieve physical recovery.

The estimator computes `max(0, vestibular - 0.55*vermis - 0.25*spinalTone)` from
mean population firing. The post-trial snapshot has approximately 1.69, 74.57 and
126.08 Hz respectively, which produces zero. That snapshot is after the active
trial; its bounded routing window (ticks 18,459–18,475) does not overlap active
motor ticks (16,745–18,367). It cannot establish the active-window component rates
or receptor-to-target delivery. The active journal itself establishes the zero
error and closed latch. `analyse-unity-recovery.py` now records both the gate
evidence and sampled transport ranges alongside those scope limitations.

All 113 existing motor/righting/original Avatar balance tests pass. In particular,
stable balance must release a latch despite tonic postural drive, and unintegrated
local vestibular activity must not acquire authority. Simply deleting the error
condition would bypass those requirements. The next diagnostic should replay
actual stable and fallen physical inputs through an isolated copy of the sensory
and postural neural circuit, with ordinary head-motion, tonic-drive and unilateral
controls. It should trace how posture error is represented before changing the
readout. No gate bypass, new live trial or body change was made during this review.
The four missing axial muscles and omitted posture transitions remain separate
limits on any claim of full get-up capability. Analyses and the completed run are
verified on D:; neuronal authority and the existing body safeguards remain intact.

## Isolated sensory-to-postural circuit study

`tools/PosturalCircuitProbe` investigates the closed error gate without changing
the running brain or attempting another physical trial. It instantiates the
original proprioceptive afferents, vestibular afferents, vestibular nuclei,
cerebellar vermis, fastigial nucleus, reticular formation and spinal motor region
in both hemispheres: fourteen in-process engines. Neuronal models, plasticity
rules and feedback-delay windows are checked against their structure-host sources.
Routing uses the existing coordinator's route selection, rewriting, hemisphere
selection and cerebellar efference-copy functions. The actual population decoder
and motor decoder remain unchanged; there is no forced error value or gate bypass.

The inputs are the first captured stable and fallen body vectors from the completed
19 October run. Holding those vectors and deliberately stepping between them is a
controlled sensory experiment, not a replay of the physical trajectory or newly
observed recovery. Each case runs six biological seconds with 1 ms neuronal ticks
and physical receptor updates every 140 ms, approximately the completed run's mean
admission cadence. This is a regularized input cadence, not its recorded irregular
wall-clock schedule. The three-stage sequence uses two seconds each of stable,
fallen and returned-stable input. Every case starts with newly initialized membrane
state, so no claim of an exact saved-brain continuation is made.

Twenty cases cross saved versus fresh synapses, source limits of 24 versus no
source limit within the subcircuit, and five inputs: stable hold, fallen hold,
stable/fallen/stable steps, fallen with afferents muted, and fallen with left-only
afferent input. Saved synapses come from the verified pre-comparison shutdown
backup on D:. Each case gets its own copied or initially empty directory. Schema,
instance identity, initial hashes and actual loaded inbound/outbound counts are
checked. Normal plasticity can operate inside each independent copy; weights are
not frozen during a case. Source snapshots and physical captures are hashed again
after every case. No service startup, HTTP request or live-state directory is used.

Per-instance traces record mean activity, incoming/outgoing spikes and feedback
queues; per-sample traces record physical error, decoded population error, bilateral
afferent/descending drive and latch state. Summaries retain budget losses, tagged
relays and queue admission losses, preventing unrestricted source transport from
being mistaken for unrestricted end-to-end delivery. The whole-brain scheduler,
outside nuclei, background-noise injection and the global source budget are not
replicated. Cortical/basal-ganglia authority is incomplete in this subcircuit, and
full motor authority and physical recovery are explicitly unassessed. Conclusions
must be limited to this circuit and its input controls.

The probe builds into isolated artifacts with zero warnings/errors. Six short
preflight cases cover both weight states and transition/muted/one-sided inputs;
all complete with finite values, exact saved-state loading and protected inputs
unchanged. The independent `start-postural-replay-window.ps1` checks those preflight
results and binary/source hashes before launching the full study in visible
PowerShell. It saves results and verified D: backups, printing completion separately
from neural discrimination or recovery quality. No live agent monitoring is used.

## Completed postural replay — 19 October

`postural-replay-20261019-082543-c12aa7` completed all twenty cases on revision
`a97396c`, with finite outputs, exact initial synapse counts, unchanged protected
inputs and zero queue rejections. `tools/analyse-postural-replay.py` checks all
12,000 recorded samples, recomposes the production population-error formula from
the component rates, and separates the initial and returned stable phases. Maximum
recomposition difference is below 0.0000003. Its output is
`postural-analysis.json` in the run directory; the completed run and review are
preserved with verified D: copies. Full motor authority and recovery were not tested.

| Starting synapses / source cap | Stable hold: error >= 0.4 / latch samples | Fallen hold: error >= 0.4 / latch samples |
| --- | ---: | ---: |
| Saved / 24 | 0 / 0 | 0 / 0 |
| Saved / unrestricted within circuit | 0 / 0 | 0 / 0 |
| Fresh / 24 | 0 / 0 | 0 / 0 |
| Fresh / unrestricted within circuit | 5 / 16 | 5 / 10 |

Each hold has 600 samples at 10 ms intervals. Latch occupancy includes its release
delay and is not the count of error-threshold crossings. Every saved-synapse case
has exactly zero population error throughout. Both vestibular nuclei emit zero
spikes in all ten saved cases. They do receive messages: for example, the saved
unrestricted fallen case admits 3,388 left and 3,503 right nucleus inputs, but neither
fires. Admission is not a measurement of membrane current or effective synaptic
strength; this identifies an input/output failure in this isolated regime, not
its cellular cause or whole-brain silence. Outside inputs, noise and membrane
continuation are absent here.

The vermis has identical sampled rate and cumulative output traces across all
twenty cases: each hemisphere emits 74,624 spikes in six seconds. Its existing
cell-autonomous pacemaker is active even with the primary afferents muted. In the
saved cases there is no incoming vermis traffic from the silent vestibular nuclei.
This does not establish a numerical fault in the HH model. It does demonstrate
why treating aggregate vermis activity as evidence of successful compensation is
unjustified in this test. With vestibular rate zero, the current subtraction
`max(0, vestibular - 0.55*vermis - 0.25*spinal)` necessarily returns zero.

Unrestricted fresh synapses do not provide a useful remedy. The muted control
crosses the error threshold in seven samples; the one-sided control crosses it in
three, with no latch in either. In the fresh unrestricted transition case, the
initial stable segment has seven threshold crossings and twenty latch samples,
the fallen segment has one of each, and the returned stable segment has no new
crossing and one remaining latch sample. This is not reliable posture discrimination.
All capped cases lose 128,896 source spikes; all unrestricted cases lose none.
Removing that source limit still fails the saved-synapse discrimination task.
Transport can matter, but it is not a sufficient correction here.

The stable negative control also needs refinement. Captured frame 22 has physical
error zero and positive support margin 0.1003 m, but pitch velocity -0.412 rad/s,
body pitch -0.0686 rad and neck pitch 0.1177 rad. Holding those positions and
nonzero velocities is not a stationary physical trajectory. The fallen frame 148
is also moving. The labels are captured Avatar phase classifications, not proof
that all balance-sensitive receptor activity should be absent in the stable case.
Strong primary activity in both phases is therefore not grounds for deleting the
population-error gate.

The next implementation target is sensory response and posture-error coding,
rather than another training-budget or source-cap increase. First measure the
vestibular input-to-membrane-to-spike response with copied saved and fresh synapses,
including conductance/current and effective-strength diagnostics. Use stationary
upright, sustained tilt/support loss, ordinary head motion, return-to-upright,
muted and one-sided controls, in addition to captured trajectories. Establish a
sensor-evoked neural representation that distinguishes these cases before changing
the error readout or authorizing a new physical trial. Tonic population activity
alone cannot certify that a fall was corrected. Existing synthetic decoder and
topology contract tests do not qualify this integrated discrimination task.
No live weights, Avatar mechanics, authority gate or running service changed
during this result review.

## Vestibular transfer comparison preparation — 19 October

The transfer mode of `tools/PosturalCircuitProbe` tests a concrete lead from the
saved state: many vestibular-afferent outbound weights are at the 0.05 floor,
and the saved vestibular nuclei also have weak excitatory receiving weights.
These facts do not establish which stage explains silence. Forty cases compare
intact saved, fresh, and three selectively altered copies: restore vestibular
afferent outbound strength to its stored baseline, restore vestibular nucleus
inbound strength, or restore both. Only existing `VesicleQuanta` values change
at case initialization. Synapse identities, learning traces, routes and ordinary
plasticity remain in place. Restoring baseline strength is an isolated causal
probe, not a learned recovery or an authorized change to live synapses.

Eight input protocols cover broad stationary support (0.16 square metres), normal
stationary support (0.08 square metres), smooth pitch tilt/return, support
displacement/return, neck yaw/return, the first eight seconds of captured motion,
muted tilt, and left-only tilt. The normal support width intentionally retains
the current transducer's tonic support-narrowing signal. It must not be confused
with a fall or omitted to make a negative control easier. Synthetic fixtures
retain the captured muscle identities but set them to stationary neutral
measurements; they are receptor experiments, not simulated mechanical trajectories.
The trajectory case resamples existing frames at the controlled receptor cadence
and preserves their original sequence/timestamp alongside the case clock.

Each full case runs eight neural seconds: two quiet, four of stimulus, two quiet
again, with 0.5-second half-cosine tilt/support ramps. Neck yaw makes two bounded
cycles during the stimulus. Full receptor cadence is 140 ms; neural steps are
1 ms with no source or global cap inside the isolated circuit. Outside nuclei,
background injection and the live scheduler remain excluded. Synthetic input
preflight verifies descriptor validity and that broad quiet/yaw controls have no
primary fall-sensitive events, while tilt, support displacement and normal-width
tonic controls do. Muted/one-sided admission checks remain explicit.

A disabled-by-default internal observer in `StructureEngine` exports value-only
observations immediately after actual receptor integration and before plasticity:
source, target cell, scheduled/processed times and presynaptic, learned and
effective strengths. The probe installs it only on the two isolated vestibular
nuclei. Complete counts/strength statistics are retained by phase, nucleus,
source, transmitter and righting tag; the first 100 events per nucleus/phase also
record immediate receptor currents. Electrical aggregates measure soma/current
peaks and spikes every neural millisecond. Ten-millisecond detail records the
most depolarized cell, highest-current cell and most depolarized stand-lane cell,
including AIS voltage, AMPA/NMDA/GABA model currents, adaptation and refractory
state. These are model electrical quantities, not calibrated physiological units.
The previously calculated net current is updated during the following membrane
step; immediate event records also retain the directly updated receptor currents.

Accounting requires integrated plus pending signals to equal actual ingress.
The analyser verifies that electrical spike counts match emitted spikes and that
sampling and the declared intervention matrix are complete. Final step snapshots
precede final route enqueue, so their ingress count can be below the final admitted
total; those final arrivals are still pending. Event-derived message IDs align
equivalent jitter events within the process and distinguish source hemispheres,
receptors, fibres and tracts. Production `HashCode` salts still differ across
processes, including cell biases: cross-host comparisons require repeated runs,
not claims of bitwise reproducibility from one case.

The observer transparency regression compares identical timed inputs with and
without observation; a first draft caught differing random message IDs and was
corrected to use identical input identities. The corrected regression and all
121 focused motor/righting/Avatar balance/labyrinth checks pass. The final probe
build has zero warnings/errors. Twenty time-compressed preflight cases complete
with finite responses, exact initial state loading, unchanged protected inputs,
closed signal accounting and electrical/emitted spike agreement. Short preflight
is a wiring check, not neural quality qualification. `analyse-vestibular-transfer.py`
saves those checks and the measured comparisons without accessing live services.
The launcher verifies binary/source hashes and starts the full study independently
in visible PowerShell, with D: backup on completion and no live agent monitoring.
Builds use isolated artifact paths; no running service binary was replaced.

## Completed vestibular transfer comparison — 19 October

`vestibular-transfer-20261019-090746-d3e7f0` finished all forty cases on `3da0bf2`.
The complete matrix validates: 32,000 neural samples, 640,000 nucleus/millisecond
electrical observations, 664,771 integrated nucleus inputs and 1,057 inputs still
pending at case boundaries, accounting for all 665,828 admissions. Source budget
losses and queue rejections are zero. Protected source captures and D: synapse
files are unchanged. This remains an isolated signal-transfer study, not a whole-
brain scheduler test, a saved membrane continuation or physical recovery result.

The table counts actual output spikes from both vestibular nuclei over each full
eight-second case, not just the stimulus segment:

| Input | Saved | Sender baseline only | Receiver baseline only | Both baselines | Fresh |
| --- | ---: | ---: | ---: | ---: | ---: |
| Broad quiet support | 0 | 0 | 6 | 18 | 1,974 |
| Normal quiet support | 0 | 0 | 6 | 18 | 1,974 |
| Tilt and return | 0 | 0 | 7 | 26 | 1,979 |
| Support displacement and return | 0 | 0 | 7 | 19 | 1,973 |
| Head motion and return | 0 | 0 | 5 | 18 | 1,966 |
| Captured motion | 0 | 0 | 10 | 24 | 1,970 |
| Muted tilt | 0 | 0 | 0 | 0 | 1,909 |
| Left-only tilt | 0 | 0 | 0 | 19 | 1,945 |

The receiving weights matter. Restoring sender strength alone leaves every nucleus
silent; restoring receiver strength allows some spikes; restoring both allows
more. In the left nucleus during tilt, ordinary vestibular input has mean
presynaptic/receiving/effective strengths 0.2604/0.2093/0.1792 in the intact copy,
versus 1.0808/1.0000/1.0396 when both are restored. Tagged righting input is already
strong at the sender in the intact copy: 1.0806 before the weak 0.2093 receiving
weight yields effective strength 0.4756. Restoring both raises this to 1.0395.
Thus a blanket explanation that all fall signals have weak source release is
incorrect. Restoring ordinary tone also contributes to the observed summation.
Left stimulus peak soma voltage rises from -57.43 to -49.10 model mV and output
from zero to fourteen spikes with both baselines restored; the right nucleus
adds four stimulus spikes. There are eight further spikes during initial quiet
and none during returned quiet in this case. Restored receiving strength is a
contributor to responsiveness, not a qualified balance solution.

The population readout still does not reliably distinguish posture. With both
baselines restored, peak sampled error is 0.606 for tilt but 0.866 for ordinary
head motion. Head motion never recruits the latch because it lacks primary
righting evidence; this guard remains useful. Tilt has one sampled latch response,
not sustained correction. Fresh connections produce 1,909 nucleus spikes with
primary afferents muted, showing substantial internally driven activity. Fresh
normal-width stationary support produces twenty-eight sampled latch responses,
despite its stationary fixture. Resetting the circuit is therefore not a remedy.
Latch/error are sampled every 10 ms; crossings between samples can be missed.
For example, restored-both support displacement has one latch sample with a
sampled error peak below 0.4. This is not evidence that the entry gate was bypassed.

Code and persisted-state inspection identify a specific learning-identity issue.
`TickCoordinator.RewriteSpikeForRoute` assigns `route.SynapseId` to every rewritten
message on a tract. `StructureEngine.GetOrCreateInboundSynapse` keys its receiving
weight and all learning traces only by that ID. Target-cell selection happens
separately, so different neurons on the tract share that same learning state.
The left vestibular nucleus still has just three stored incoming entries after
the intact tilt case. Its single vestibular-afferent entry remains 0.20932482,
while retained integration samples from that source reach cells 0, 1, 7, 25 and
92. The corresponding source path and strength can therefore not represent
independent learned connections to those cells. This pooling is confirmed by the
implementation and captures; its share of the standing failure has not yet been
isolated experimentally.

The next change should preserve original captures/checkpoints and test distinct
receiving connection identities on copies, with a defined treatment of legacy
pooled weights. Learning must use the target cell's actual activity and keep its
traces separate. The sender's learning rule also warrants audit: it currently
uses its own activity times 0.35 as a postsynaptic proxy. That is a code finding,
not proof of why historical weights became weak. After connection/learning
ownership is verified, require sustained tilt/support discrimination and quiet,
motion, muted and unilateral controls before changing the balance readout or
running another physical trial. No strength reset, gate bypass or live neural
change was applied during this review. The analyser now retains per-protocol
weight comparisons and separate per-phase spike counts for cluster baselines.
