UNTESTED DRAFT (2026-12-03, lane L2 quant15): built and checked on the host only, never played. Nothing here goes to the Un-Nerf Compendium.

# Heart & Soul 2.0.6 (lane P2's Dome/Factory LIVE) on rematch/livegen-q14

A copy of `gen3-hacks-live-p2` (P2; its README is `README.p2.md`). It now builds on `gen3-hacks-live-l2` (tools, livecommon
with the q14 blob, uc_live, lgreq) instead of K3's `gen3-hacks-live`. `x3/tools/k1.py` has the same `h1_ranges32()` fix as
gen3-hacks-live-l2 (the LIVE region search avoids H1's LEVEL255/EVTOTAL IPS32 bytes). `tools/pkg_live.py` compares every
add-on with P2's: REMATCH-POOL, FACILITY255, FACILITYHACKMONS-POOL, PIECES, CHOICES byte for byte; REMATCH and
FACILITYHACKMONS (LIVE) differ only inside their own or P2's sites and hold the q14 blob (6284 B) byte for byte.

Gate (`gate.sh`, `gate.out`): GATE PASS. gate.json 354 checks, 0 failed (P2 Dome/Factory build checks 47/47); free EWRAM
check pass; unicorn K3 cases 680 / 616 generator calls, 0 failures; Dome/Factory 208 cases / 2032 calls, 0 failures,
deepest stack 1176 B, Dome rebuild after a reset 5,396,496 Thumb instructions (15 calls). build.sh all = the packaged
LIVE set, build.sh none = the plain hack.

Supersedes `gen3-hacks-live-p2/out` (Heart & Soul, every add-on).
