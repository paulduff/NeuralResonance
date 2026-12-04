# Actual feedback logging repair

The completed `native-active-feedback-20261204-ca873d` passed all 58 component
cases. Both native Unity cases initialized and reached physical step 2. The
first `NativeCanalMotorLoop.PublishNext` returned, but its outer evidence writer
could not serialize canonical strings of 197,008,950 and 191,967,360 characters.
The detailed failure writer hit the same string-token limit, leaving incomplete
failure JSON. Their complete original error fields and acknowledged native
endpoints remain readable; later owner snapshots cannot be reconstructed from
the truncated tail. There are zero saved full feedback frames.

Both original/D: inventories contain 3,294 files and 493,137,899 bytes each.
The archived source contains 2,389 Git files at
`03aed0ba014cc0663231770c9eddb6f3042957fa`. Runtime and executable identities
match, and all three component analyses reproduce exactly without model/test
execution. Manifest SHA256 is
`CE5C3DC321F17E272F6508AA744F52070422F4015B8795EFBC088318C87D027A`.
The six-file review plus manifest is preserved in repository artifacts and
`D:/DNNE-desktop-runs/UnityWorld/native-active-feedback-20261204-ca873d-review`.
Original status remains FAILED; native invocation alone is not control evidence.

## Storage change

The driver now archives strings longer than 1,048,576 UTF-16 code units as
standalone exact UTF-8 gzip blobs. The small JSON reference records the original
SHA256, byte count, UTF-16 length and fixed hash-derived relative path. An index
retains each unique blob. Existing inline strings remain unchanged; original
canonical fingerprints and neuronal acknowledgements do not change. This
avoids quoting the largest canonical string inside another JSON string token.
It does not reduce sample counts, remove original state, or change kernels.

The independent Python reader rejects unknown/changed references, unsafe paths,
wrong lengths/hashes, missing/corrupt blobs and unexpected archive files. It
reconstructs original strings before the unchanged causal/numerical assertions.
The primary error is separately flushed before attempting detailed failure
capture, so secondary logging failure cannot replace the original exception.

## Retry

All previous 58 cases remain, with six archive controls: exact inline strings,
threshold crossing, repeated nested Unicode strings, a 197,008,951-character
payload plus Unicode/escapes, overwrite rejection and invalid-Unicode rejection.
Independent readback checks all six captures and eight corrupt-reference/blob
controls before Unity. This is evidence-storage testing, not model integration.

The two native cases retain the original body, 294 detailed motor owners,
147 source muscle rows per side, two active sensory sources, 8 physical
intervals, original 8,192/16,384 sensory resolutions and every numerical bound.
The loop, biological equations, motor/axon owners, geometry and keepalive
are byte-identical to the failed candidate. No existing failed result is reused
as a passing full-loop comparison. Tests run only in visible PowerShell; await
Paul's final backup/footer before inspecting results.

This repair does not establish closed-loop accuracy, sensory/motor physiology,
native live-brain authority or standing. The earlier hip-coverage audit remains
independent: the existing Avatar groups are preserved, while additional named
hip paths and wrapped knee support still need anatomical/native integration.

## Retry launch

Candidate `c41060952f59388ec5def971b495f883a2031785` was committed and pushed before freezing
`D:/DNNE-build-work/native-active-feedback-20261204-260ae9`. Both data-only
preflights passed. The initial D: mirror contains 2,646 files plus manifest at
`D:/DNNE-desktop-runs/UnityWorld/native-active-feedback-20261204-260ae9`.

The frozen launcher started independent visible PowerShell task
`DNNE-Active-Feedback-97001e4ffc72`. This is the only pending completion report.
No postlaunch process, status, log or result was inspected. Wait for Paul's
final backup/footer before evaluating it. Author builds passed with zero
warnings/errors; runtime tests and native outcomes remain prospective.
