# Review-packet verification (December 24, 2026)

| Gate | Result |
| --- | --- |
| Public Toolkit pinned old/new/tag revisions accessible | Pass; new/tag marker kernel blob equal |
| Four Round 4 modules | Exact Git blobs match pinned research base, unchanged |
| Synthetic kernel comparison | Pass; regenerated JSON values equal checked-in marker-comparison.json |
| Two-bone review acceptance, Bforartists 5.3 Alpha | Pass left and right; incomplete confirmation refused, edit honored, ordinary arm posed |
| Same fixture, Blender 5.2.2 LTS | Pass left and right |
| Surfaced comparison, Bforartists 5.3 Alpha | Pass; regenerated JSON values equal checked-in surfaced-results.json |
| Actual current BoneCraft wizard, public 0d9d05c source archive, Bforartists 5.3 Alpha | Exit 0, marker-specific assertions passed; 25-bone rig, 0 shape keys; collection UI/correctives skipped; direct-register preferences KeyError diagnostic. These unrelated integration paths are not qualified. |

Reproduction uses disposable files, factory startup and --disable-autoexec; no user project rig or add-on installation altered. The test script portability changes only path/environment resolution and explicit namespace loading, not the underlying marker or limb logic. These are synthetic and selected functional tests, not a production Rigging Kit patch.