# Attaching the lower leg muscles after the passive step

The [floor study](DNNE_Avatar_Contact_Results_2026-12-14.md) changed where the body starts relative to the ground. The first two skull samples are needed to measure acceleration. Between them Unity takes one passive physical step. The floor can already affect the leg geometry during that step. Copying a fibre length from the earlier drop could put a spurious force into the first active interval.

## Procedure

[Prepare](../tools/sole_population_start.py) with the repository Python environment and `-I -B tools/sole_population_start.py prepare`. Back up and verify the new package. Use its frozen [PowerShell launcher](../tools/start-plantar-point-window.ps1) with `-PackageDirectory`. The independent visible window runs the checks, preserves the results and stays open. Read results only after the operator reports completion.

The five independent player recordings come from `sole-start-20261214-4c1b0c`. They cover the original drop and the floor placement at both step sizes, with a second floor run at the larger step size. Only the hello and first acknowledged step enter the initializer. Check the original session and hashes, the movement of the two named tendon paths, the foot receipts and the absence of any muscle effort. Preserve the measured path velocities even though the new internal fibre starts at zero speed. Reject a swapped path, a reset clock, another session's request, an imposed tension and a stale observation hash.

Use the four conditions from `muscle-population-initial-20261123-370cb9-review` at each measured start. Both legs keep their own candidate geometry, their original bounds and all 147 slow motor units. The 53 fast rows remain outside this study. Both the reference and source dimension choices are evaluated. Only the measured path length and physical time change. No old firing history or learned state is attached or overwritten.

## Reading the outcome

Require the 321 declared managed cases and the original passive solution records. Use the same [independent 80 and 110 digit check](../tools/muscle_initial_balance_reference.py) for all 20 results. Require the floor repeat to reproduce identical solutions. In `attachment-summary.json`, inspect the residual that the old fibre length would produce under each measured path. Report it in newtons and as a multiple of the original force allowance. Require the stale floor control to fail the independent numerical check before publishing any candidate declarations.

The `initial/<history>/population.json` output supplies only the two source-dimension starting values and the complete parameter table for the existing feedback loader. The separate `attachment.json` binds them to the actual measured time, lengths, velocities and source receipts. A future fresh player must verify its own passive endpoint before using those values. Reusing them for an evolved muscle, changing an existing session clock or applying forces to the preceding step would invalidate the experiment.

This measures force balance inside a freshly attached muscle. It cannot establish anatomical fit, whole-body equilibrium, motor authority or standing. The original native feedback timing study keeps its original start so the timing comparison stays interpretable.

## Connecting the floor start to the active player

The [study preparer](../tools/native_plantar_study.py) offers three paths. Each uses a clean pushed revision, a verified initial copy and a visible PowerShell window with a final backup. Wait for the operator to report completion.

- `prepare-floor-controls` uses embedded fixtures. It checks 20 passive-balance cases, seven motor and sensory setup cases and [13 attachment cases](../tests/NeuralResonanceEngine.DNNE.Tests/NativeFloorAttachmentTests.cs). The fixture has deliberately different velocities on the two sides.
- `prepare` with the timing and storage reviews freezes the original drop at `6beb649433fba82c60fe79dbdd87d84b02f7a003`. The original source archive, player, 690 managed cases and analysis code remain together.
- Adding `--floor-review <completed-package-name> <review-manifest-SHA256>` selects the active floor experiment and 723 managed cases. It requires the successful reviewed 20-root result and both protected copies of the selected inputs. Verify space for both modes and backups before each experiment. Run the timing studies separately.

The [floor input reader](../tools/native_floor_input.py) takes the original floor hello and first unforced endpoint from `4c1b0c`. It retains the old drop as a geometry control. It verifies the left and right muscle dimensions and all 147 parameter rows against the original declarations. Only the expected starting records and the two muscle initial conditions change. No prescribed events are imported.

The player uses the existing one-time rigid placement before step zero. Both skull observations come from the fresh session. Its physical states before and after the step, path lengths and velocities must match the saved floor start. The [attachment check](../tools/NativeMotorBridgeProbe/NativeFloorAttachment.cs) solves both passive balances again using this session's motor contacts. It requires the same fibre lengths, zero activation and bounded residuals before binding. There is no external stabilizing torque or repeated pose adjustment.

Both visible experiments start paused and advance explicitly for the same duration. During analysis, check the translation of all 15 links, unchanged mechanics, observed head and foot state, initial tension and the first force command. Verify all eight sessions independently. Compare touch with its matched cut at each resolution within a placement. Correct attachment alone cannot establish a useful response.
