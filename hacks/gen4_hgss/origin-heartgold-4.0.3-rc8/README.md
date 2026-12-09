**UNTESTED BETA (built 2026-12-08). Booted on libmds only; nobody has played it.**
# Origin HeartGold 4.0.3 (English rc8): the one Un-Nerf patch

Apply to the plain rc8 ROM (SHA-1 `a54a647599d59ed0060dfc4375c289d6e041318a`). Result: SHA-1 `d7435ff110dcfc59ef50157e9ba58e8f5179b32d`, CRC-32 `82b3c1c9`, 278798848 bytes (the patch pads the ROM with 0xFF).

| file | format |
|---|---|
| `OHG403-EN-rc8_UnNerf.xdelta` | VCDIFF (xdelta3 3.0.11, `-9 -S djw`) |
| `bps/OHG403-EN-rc8_UnNerf.bps` | BPS |

Built by `block-sources/nds-gen4-5/builders/unified/hacks.py ohg` (STEPS LEVEL255, EVTOTAL; builder `builders/postgame/ohg-q16/ohg_caps.py`).
It holds what the hack's add-ons offered: LEVEL255 (levels to 255, level display 128-255 fixed) and EVTOTAL (510 total lifted).
Not built, because no builder supports this hack: REMATCH (the hack replaces the battle overlay and trainer data), FACILITY255
and FACILITYHACKMONS (the Frontier code changed), gym teams (the HGSS writer takes USA IPKE/IPGE only; this hack is IPKJ with its
own trainer data), PIECES, take-all, self-trade, catch every.
Earlier add-ons are in `history/`.

PCEVENTS (the event deliveryman, in the HeartGold / SoulSilver defaults) was tried on 2026-12-09 and is not in this patch:
the hack's header is IPKJ and none of the five functions the builder hooks (Mystery Gift get/free, FreePgtSlotInternal,
LCRNG, save checksum) is at the HeartGold address or has the retail bytes there (`builders/pcevents4/build_pce4.py`
stops at its signature check), so the hack's own rebuilt code would need its addresses found first.
