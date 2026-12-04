# Fixed anatomical hip attachment mapping

The new named Unity paths currently cover ankles. The existing Avatar already
contains hip, knee and trunk muscle groups; those remain in place. This optional
mapping extends the named anatomical candidate toward hip control, without
replacing those groups or claiming that the current two-TA feedback run can stand.
The pending `native-active-feedback-20261204-260ae9` capture was not accessed.

## Original inputs

The preserved Rajagopal source has three gluteus medius subdivisions, three
gluteus minimus subdivisions and piriformis per side whose paths have only fixed
pelvis/femur attachment points and no source wrapping. All 14 paths and 30 points
are retained in original order, with source names, body identities and literal
coordinates. Moving/conditional points and wrapped muscles are excluded from
this fixed-path mapper; their source definitions remain preserved.

`capture_hip_anatomy_input.py` copied verified completed source/native evidence,
validated the original XML identities, and retained both hip frames, femoral
knee origins and original native body landmarks. It did not calculate mapped
coordinates, forces or joint trajectories. Its 10 files plus backup manifest
are preserved in `artifacts/hip-anatomy-input-20261204` and the matching D: folder.
The embedded test fixture is the same input object, including original evidence.

## Declared mapping

The pelvis frame uses the midpoint of its labelled hip centres. The actual
left-to-right direction is retained, including asymmetry. A declared superior
hint supplies the remaining orientation; source and native handedness are
explicit. The uniform scale is the ratio of native to source hip spacing.
Each femur independently uses its original hip and knee material landmarks,
an anterior hint, explicit handedness and its own segment-length ratio.

These are similarities of attachment geometry, not a fit to anatomical tissue.
Hip and knee joint-centre positions alone do not calibrate pelvis depth,
muscle surfaces, collision avoidance, strength or moment arms throughout motion.
No force, body mass, muscle fibre/tendon length, calcium parameters or motor-unit
population is inferred from these scales. Source knee mechanics are preserved
as evidence but not imported. Wrapped hip extensors and knee/patella support
remain separate work; straightening their source paths would lose mechanisms.

`AvatarHipMuscleFrameMap` accepts a fixed path crossing the pelvis and exactly
the declared ipsilateral femur. It rejects opposite-side/unknown/missing bodies,
retains every attachment and creates a geometry/provenance fingerprint. It
does not change the live Avatar, native player or pending neuronal experiment.

## Prospective checks

The independent visible PowerShell study selects 19 new hip controls and all
25 existing anatomical-frame controls. These check preservation of both hip
centres and individual thigh landmarks, asymmetric frames, reflection and axial
directions, explicit side labels, invalid frames/body identities, path order and
all 14 original fixed paths. It then compares all 30 mapped hip attachments
against independent 80/110-digit calculations and retains the earlier 44-point
lower-leg mapping comparison. Coordinate error remains limited to 1e-12 m and
reference agreement to 1e-60 m; neither bound is a claim of anatomical fit.

The optional runtime and test assembly compile. Tests and comparisons have not
yet run. No native force application, physiological recruitment or standing
is established by author compilation or a future coordinate-only pass.
All execution stays in visible PowerShell without live monitoring; await Paul's
final backup/footer before inspecting saved results.

## Launch checkpoint

Candidate `6751b7a4862eb032ed2d9b1bd7766d03ba9f870c` was committed and pushed before freezing
`D:/DNNE-build-work/hip-muscle-mapping-20261204-b2ee23`. Both data-only preflights
passed. The initial D: mirror contains 2,421 files plus manifest at
`D:/DNNE-desktop-runs/UnityWorld/hip-muscle-mapping-20261204-b2ee23`.

The frozen launcher started visible independent task
`DNNE-Hip-Mapping-dc0aff4df852`. No postlaunch process, status, log or result
was inspected. Both this geometry window and feedback window `260ae9` await
Paul's final backup/footer. This source change does not alter the frozen
feedback run. Compilation passed with zero warnings/errors; model control,
anatomical fit and standing remain unqualified.
