UNTESTED DRAFT (2026-12-02, lane H1): built and applied to copies only (build gate); nobody has played it. Nothing went to the Compendium.

# H1: lane R8a's Gen 4 / Gen 5 display fix on lane R8c's hack builds

Lane R8c built LEVEL255 for Following Renegade Platinum and Blaze Black 2 / Volt White 2 Redux (and their EVless builds)
before lane R8a's display fix existed. This folder rebuilds those add-ons with it. Lane R8c's and R8a's folders are read,
never written (`r8c-hacks45/base/*.nds` and `roms/*.nds` are the inputs).

- `h1_gen4.py` / `h1_gen5.py`: copies of R8c's `r8c_gen4.py` / `r8c_gen5.py` (BLOCKS list at the top, one line per block,
  all on by default) that also import `gen4/display_gen4.py` / `gen5/display_gen5.py`, copies of R8a's sources whose build
  folder is this one. R8a's sites are found by code shape in the hack's own ARM9/overlays and checked against its bytes.
  - Gen 4 (FRP, Platinum engine): summary screen level byte widened (5 reads, write masks), hide-gender moved, battle
    party screen (overlay 13) the same, String_FormatInt grows its field (ITCM helper h_r8a_sfi). 35 sites, as in retail Platinum.
  - Gen 5 (Redux): battle party list, PC box (egg flag moved), traded-Pokemon record clamp, GFL_WordSetFormatNumber
    growth (helper R8NUM) inside LEVEL255; and R8a's PWT FACILITY255 rule (helper E2PWT) inside FACILITY255.
- `gate_h1_gen4.py` / `gate_h1_gen5.py`: R8c's gates, output to `out-h1/<key>/` (new folders): all-blocks ROM, add-ons
  (singles, combined where blocks share bytes, pairs, full set), proofs, addons.json, caps-signatures.json, SHA1SUMS.
  Keys: `frp+pieces` (default, over `base/frp-un+pieces.nds`), `frp` (over the hack's Un-Nerf build), and the same two
  variants for bb2r, bb2r-evless, vw2r, vw2r-evless.
- Run (heavy, through slot2) with lane R8c's venv python: `slot2.sh <venv>/python -B gate_h1_gen4.py frp+pieces frp`.
