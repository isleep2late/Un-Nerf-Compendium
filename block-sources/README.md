# is2l v1.0.4 Un-Nerf block sources (staging for the Un-Nerf Compendium)

UNTESTED DRAFT staging tree, made by `rebuild-staging.py` from unc-gbjp/work. Owner's model: go into the source, comment out whatever block you do not want, then build and patch your own dump.

- `<family>/<game-or-hack>/README.md`: how to turn a block off and rebuild; decomp overlays for the Game Boy games.
- `<family>/builders/`: the builder sources of that family, paths as under unc-gbjp/work.
- `shared/generator/`: the team generator (rematch/) every LIVE block links.
- `MANIFEST.tsv`: path, size, sha256, source. `LEFT-OUT.tsv`: every file not staged and why.

## Builder folders per family

- gb-gen1: `oak/c7tools`, `w1live-q15b/gen1/c7tools`, `w1live-q15b/gen1/formA`, `w1live-q15b/lg`
- gb-gen2: `w1live-q15b/gsc/c7blocks`, `w1live-q15b/gsc/c7variants/tools`
- spaceworld: `spaceworld-level255-r1`
- gba-gen3: `postgame/gen3-caps`, `postgame/gen3-live-k4`, `postgame/gen3-live-k4-l2`, `postgame/gen3-live-q13`, `postgame/gen3-live-r1`, `postgame/gen3-live-r1-l2`, `postgame/gen3-live-z3`, `postgame/gen3-q7`, `postgame/gen3-r8a`
- gba-gen3-hacks: `postgame/gen3-caps`, `postgame/gen3-choices`, `postgame/gen3-hacks-h1`, `postgame/gen3-hacks-h1-q13`, `postgame/gen3-hacks-h1-r1`, `postgame/gen3-hacks-h2`, `postgame/gen3-hacks-h3`, `postgame/gen3-hacks-k1`, `postgame/gen3-hacks-k2`, `postgame/gen3-hacks-live`, `postgame/gen3-hacks-live-l2`, `postgame/gen3-hacks-live-p2`, `postgame/gen3-hacks-live-p2-l2`, `postgame/gen3-hacks-live-q13`, `postgame/gen3-hacks-live-r1`, `postgame/gen3-hacks-r8b`, `postgame/gen3-hacks-x1`, `postgame/gen3-hacks-x2`
- nds-gen4-5: `postgame/blocks7-gen4`, `postgame/caps-gen4`, `postgame/e2-gen45`, `postgame/hacks-gen45-h1`, `postgame/hacks-gen45-live`, `postgame/r2-rematch-g45`, `postgame/r2-rematch-g45-l2`, `postgame/r8a-display`, `postgame/r8c-hacks45`, `postgame/w3-live45`
- 3ds-gen6-7: `postgame/gen67/caps-c5`, `postgame/gen67/live-w4`, `postgame/gen67/live-z1`, `postgame/gen67/live-z1-l2`, `postgame/gen67/post-e1`, `postgame/gen67/src-q7`, `postgame/gen67/tools-q7`
- switch: `postgame/switch-gen89/bdsp-q14`, `postgame/switch-gen89/bdsp-q14-l2`, `postgame/switch-gen89/bdsp-q8`, `postgame/switch-gen89/caps`, `postgame/switch-gen89/lgpe-q8`, `postgame/switch-gen89/q7blocks`, `postgame/switch-gen89/swsh-amx`, `postgame/switch-gen89/swsh-mod`, `postgame/switch-gen89/swsh-q8`, `postgame/switch-gen89/w5-live-l2`, `postgame/switch-gen89/w6-livelua`, `postgame/switch-gen89/z2-live-l2`, `postgame/switch-gen89/za-q14`
