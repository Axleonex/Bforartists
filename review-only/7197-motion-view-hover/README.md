# Review only: Motion View hover retention (#7197)

This branch is a review packet, **not a production PR** or a resurrection of the whole Ghost Tool add-on. It is based on the archived research revision fc42737a4fa74e5fced8e97d0a79fe16564aef46. The modified native.diff is the archived prototype from #7362, not master or a Tier 1 integration. The intended production branch must be agreed.

## Specific bug and change

The original pointer picker loses the hovered frame between sampled points and briefly draws the playhead section. The small C++ change (51 lines, hover-retention.patch) retains the current valid pick while the pointer remains near either adjacent visible projected path segment. Normal point picking still acquires the next sampled point; leaving the path clears the pick. No change to clicking from off-path, forced picks, playback, or add-on architecture.

- Exact original native archive blob: 365f2359009d874c666662d756d1610881225d72
- Exact patched archive blob: dc8ff2cb81e0edeb87aa5b3506f9975640b18df5
- Native archive applies to upstream 4ade3777af8a58f19e0768cbe9ad21f7a53e9ec7.
- The exact native patch was extracted from local experiment 1ba09d625d3f46228719d4cc627f1216fdf0708f atop the reconstructed archive. The patched archive reconstructs the previously GUI-qualified source tree 9b9f0655b11d6d937607d2a224cdc725bef78f61. No production build is claimed.
- The branch changes the archived native.diff to show the proposal in context. For a future port, use hover-retention.patch as a small reference; do not merge the research archive into master.

## Reproduce the scoped test

Use separate disposable native source checkouts at the exact native base; apply the original archive for baseline, and the patched archive for the experiment. Build each with the matching Bforartists dependencies. From a writable scratch directory, copy the two Python scripts. Generate the wholly synthetic one-bone cube fixture (no provided assets) with `bforartists --background --factory-startup --disable-autoexec --python make_hover_fixture.py -- hover.blend`. Run the actual graphical build with `bforartists --factory-startup --disable-autoexec --enable-event-simulate hover.blend --python verify_hover_local.py`. Use isolated user resources, and do not run on artist files. The harness writes diagnostic JSON and wrist-hover-events.jsonl beside the copied script. Use separate scratch directories for the two builds.

Actual Windows GUI logs (baseline.jsonl / patched.jsonl): baseline reproduced fallback at both midpoints; patched hovered section remained stable at both midpoints, acquired both sampled endpoint frames, cleared off-path, and playhead stayed at 4. This is the synthetic one-wrist Vulkan fixture, not all rigs/backends, not performance qualification, and not a claim that the full #7197 feature is done.

For discussion: https://github.com/Bforartists/Bforartists/issues/7197