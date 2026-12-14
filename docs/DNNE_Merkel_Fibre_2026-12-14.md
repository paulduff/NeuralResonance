# A touch fibre attached to an identified sole region

## Why isolate the nerve

[The completed load replay](DNNE_Plantar_Input_2026-12-14.md) supplies a clocked force for each foot and a Unity estimate of the distribution among four sole regions. It does not supply compressive stress in skin. The existing contact endpoint in ControlProgram selects sides using the position of a contact relative to the pelvis, then creates SpikeMessage objects from normalized mechanical features. The separate body path normalizes each regional load by 500 N. These remain available as the original implementations. Neither establishes firing of a particular nerve from its own electrical state.

The isolated CPU candidate anchors a field to a foot and a sole region. Fields keep the same address when feet cross. The field reader returns the encoded regional newtons with no conversion. The nerve takes prescribed local compressive stress in pascals. There is deliberately no automatic path from net link impulse or the nominal 8,000 mm² collider area to that stress. A mechanical transfer model and calibration are still needed.

## Biological source and limits

The candidate uses the wildtype row with ultra-slow inactivation, equations 1–4 and the end-organ circuit in [Gerling et al., 2018](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1006264). The model was developed with mouse data. It describes one slowly adapting type I afferent. [FootSim](https://pmc.ncbi.nlm.nih.gov/articles/PMC9829801/) models the distinct mechanics and afferent populations of human soles. Neither source justifies a direct calibration from the current Unity link forces.

* Each trigger site receives signed changes in internal stress. Three histories decay with 8, 200 and 1,744.6 ms time constants. The current coefficients are 0.74, 0.24 and 0.07 pA/Pa. The second term uses 87% transient and 13% held stress. Only the summed current per complex is rectified. Releasing pressure retains the negative histories.
* Four sites sum 8, 5, 3 and 1 complexes respectively. The model uses 5 GΩ and 30 pF per site, a 30 mV threshold relative to rest, shared reset and 1 ms absolute refractory time. The largest cluster comes first for an exact tie. A spike identifies the first site that fired. An event here is a reduced model crossing without conduction into the spinal cord.
* Each held stress is available at the beginning of the interval. The candidate splits the analytic current at extrema, rectification boundaries and the current that would maintain threshold. It integrates the leaky membrane exactly for the exponential forcing on each piece, subject to floating-point error. The first upward crossing is located by bisection. All sites retain their stimulus history during refractoriness.
* Session, cell, side, field and ordinal identify an event. The same interval can be retried exactly. It cannot consume a second input or advance twice. No dose tuning, random noise, pulse rate mapping or learning rule is introduced.

## Prospective checks

Run 252 component and regression cases, including 18 new tests. Then evaluate quiet, weak, prolonged hold, partial release, high-drive refractory, separate-site and staggered-site stress patterns. The amplitudes are computational challenges. A human sole pressure measurement cannot be inferred from them. Store all C# endpoints and events at 1 and 0.25 ms. A separate Python implementation sums the original stress jumps at every derivative evaluation and integrates the four voltages jointly with adaptive DOP853 and RK45. Both runs of this reference share its equations. They are independent of the C# recurrence.

Require equal event counts, order, initiating sites and stable identities across the two native resolutions. Maximum absolute differences are limited to 1e-8 Pa for stress histories, 2e-9 pA per complex, 1e-6 mV for voltage and 1e-6 ms for crossing time and residual refractoriness. The reference methods must agree to one eighth of those bounds. Every individual trigger site must be able to initiate an event in the separate-site case. Preserve all failed measurements and the fixed criteria.

Even a pass leaves human calibration, pressure transfer, the remaining fibre types, observed somatic delivery to identified receiving cells, coupled timing and Avatar standing open. No live service, body, editor selector, neuronal learning or old save is changed.

## Launch record

The candidate and test assemblies compiled without warnings or errors. Source `cdd889780b67fe6440a7f5e61febce2fc21e434c` was pushed. The package `merkel-fibre-20261214-7e9b5f` preserved both the reviewed load summary and the numerical environment. The initial D drive backup verified 2,467 files plus manifest. An independent visible PowerShell task was started. No live monitoring.

## Completed result

Paul reported the final footer for `7e9b5f`. The [saved evidence review](../tools/review-merkel-fibre-20261214.py) verified 3,096 files in each copy, 2,458 archived Git files, the managed runtime and both binary inventories. The five review files are also backed up on D. Manifest prefixes are E5C2B54A and A98D4955 respectively.

All 252 cases and all seven numerical comparisons passed. At both temporal resolutions the seven input histories produced the same 64 event identities in total. Quiet and weak input produced zero spikes. The sustained stress produced 31 spikes, with the first interval 10.45 ms and the last 103.85 ms. Partial release yielded six spikes, the refractory challenge 13, the separate-site trial ten and the staggered trial four. All four cluster sizes initiated events in the separate-site trial. The largest timing discrepancy across both candidate resolutions against the tighter reference was below 1.24e-10 ms for these stimuli.

These are numerical results from prescribed internal stress. Preserve the exact events when checking the somatic route. A vestibular message or a withdrawal stimulus would be the wrong input.
