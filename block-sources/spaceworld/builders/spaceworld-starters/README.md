Checked 2026-12-09 (gb lane round 2) in the libmgx emulator: the demo intro gives all three Johto starters (EN, JP Gold, JP Silver debug).

# SPACEWORLD-STARTERS: all three starters in the Space World 1997 demo
Trees: copies of `spaceworld-level255-r1/jp` and `/en` with the overlay files from
`block-sources/spaceworld/spaceworld-japanese/pokegold-spaceworld/overlay` and
`block-sources/spaceworld/spaceworld-english/pokegold-spaceworld-en/overlay`.

- Switch: `DEF UNC_STARTERS EQU 1` (Japanese) / `UNC_STARTERS EQU 1` (English) in `constants/battle_constants.asm`.
- Japanese: `engine/unnerf/starters.asm` is included at the start of "Bank 35 Overdump" after the 23 `ret` bytes;
  the overdump INCBIN starts that many bytes later. `maps/SilentHillLabBack.asm` calls `UnNerfGiveStarters`.
- Both: `engine/movie/oak_speech.asm` GiveRandomJohtoStarter / GiveRandomJohto gives #152, #155 and #158 at level 8
  (same size; the demo's PLAY POKeMON start only calls this, never the lab).
- English: `scripts/UnNerfStarters.asm` is linked at the end of bank $34 (`layout.link`); `scripts/SilentHillLabBack.asm`
  calls it.
- `build.sh` (through `results-logs/slot2.sh`): builds out/{jp,en}-st (LEVEL255 off, STARTERS on), -off (both off,
  equals the postgame Un-Nerf outputs byte for byte: cfe4935e, 4b3fb187, d8d07ade, ea6b024e, 7078204e) and -all.
- `package.py`: writes `addons/<folder>/STARTERS.ips`, checks IPS and BPS apply to the base and give the switch-on
  build, and that LEVEL255.ips + STARTERS.ips on the base equals the all-on build except the global checksum.
