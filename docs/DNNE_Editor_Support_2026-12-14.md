# Editor support readings

The World tab reads the in-process WorldSim snapshot. Its [ankle-angle model](../src/NRE.SimAvatar/AvatarArticulatedBody.cs) estimates regional load shares. The separate [Unity study](DNNE_Plantar_Contacts_2026-12-14.md) records individual contact impulses alongside Unity's earlier contact-count estimate. Neither Unity stream supplies this inspector. The grouped outputs are forces in newtons.

WorldSim stamps a physical tick only on completing a step. Reset, respawn and external acquisition clear this stamp. A paused world retains an existing completed sample with its tick. Releasing Unity ownership requires a new WorldSim step before the inspector can present readings again. The editor still starts paused and now honours StartPaused on world reset. An external lease indicates ownership only.

The editor checks the source and tick and applies the shared plantar contact limits to each side. Valid totals survive a missing or incompatible split. A dash signals an absent reading. A real zero remains visible and small positive loads below half a newton display as less than one. Stale snapshots, HTTP failures, missing articulation and superseded polls cannot leave old foot readings displayed as current. Rendered posture, balance, ground state and muscle list follow the same sample boundary. The preview mesh can still show an initial pose.

[Controls](../tools/editor_support_study.py) include the existing editor host suite, lease controls and local runtime step, pause, reset and handoff checks. The [JavaScript fixture](../tools/test-world-support.mjs) exercises the actual polling module against element IDs from the Razor page. This checks rendering logic without starting a browser, live world, Unity session or DNNE. Browser layout, actual feedback and standing are outside this check.

## Operator check

Revision `a010932cafc1338f8178a14fba353cc46dc29ba9` compiled with zero warnings or errors. The JavaScript syntax, PowerShell parser and prospective inventory were checked. Initial D drive backup verified 2,494 files plus manifest. Launched `editor-support-20261214-ea0e01` as independent visible PowerShell task `DNNE-Editor-Support-a55a557147a9`. Wait for the final operator report before reviewing the test results.
