UNTESTED DRAFT (2026-12-03, lane R1 (quant14) over lane Q2's gen3-hacks-live-q13, FireRed family only). Built only; nothing here was booted, played or run on a device.

# Ghost Grey / Vega / Odyssey: POOL move and item ids through the hack's own tables
Only `fr/` (ghost-grey, vega, odyssey) is rebuilt here; `em/` holds only Q2's tools (romdata needs g3text). Every other hack,
and the Emerald family / Elite Redux / Heart & Soul / SoulGold, stays Q2's (`../gen3-hacks-live-q13`).
- `fr/tools/h2.py` `id_maps()` / `remap_ids()` (called from `remap_party`, POOL only): every move id of a baked POOL set is
  checked against the hack's gMoveNames, every item id against its gItems (name, and hold effect at byte 18 of the 44-byte record).
  A move with the same name keeps its id; otherwise the hack's id of that name; otherwise the hack's damaging move of the same type,
  closest in power, of the mon's better attacking side (Atk vs SpA) when the hack has a physical/special split, not already in the set.
  An item keeps its id when the name or the hold effect matches (a renamed item); otherwise the hack's id of that name; otherwise the
  first item with the same hold effect; otherwise no item.
- Result (`fr/pkg.log`, PKG fr PASS; `fr/out/hacks/<hack>/gate.json`):
  - Ghost Grey: every move matches; 17 items are renamed by the hack (e.g. Leftovers = "Rotten Food") with the same hold effect,
    so ids are kept; REMATCH-POOL and FACILITYHACKMONS-POOL = Q2's byte for byte.
  - Vega: every move and item matches; REMATCH-POOL = Q2's byte for byte.
  - Odyssey: ids 354 and 344 are Nasty Plot and Wild Charge in the hack (FireRed: Psycho Boost, Volt Tackle), which the hack does not
    have: replaced (Psycho Boost -> Arcane Blast / Zen Headbutt, Volt Tackle -> Thunder / ThunderPunch by the mon's side); Focus Band
    (196) is the hack's Focus Sash, same hold effect, id kept. REMATCH-POOL differs from Q2's only inside its own sites.
  - Every LIVE add-on and every other add-on = the earlier lanes' byte for byte (pkg_live's own checks).

---

(lane Q2 text follows)

UNTESTED DRAFT (2026-12-03, lane Q2 over lane K3's gen3-hacks-live). Built only; nothing here was booted, played or run on a device.

# Gen 3 hacks: 16-byte facility hooks (Emerald family, Elite Redux) and hack species in Ghost Grey / Vega / Odyssey POOL sets

A copy of `../gen3-hacks-live` (K3) tools, tables, sources and generator data (`em/out/gen`, `x3/out/gen`, `fr/out/teams`,
`*/build/*.json`); K3's folder is untouched. Only the hacks below are rebuilt; every other hack stays K3's.

## 1. Hooks that kept r3 (Emerald family and Elite Redux, FACILITYHACKMONS LIVE and POOL)
The 8-byte hook `ldr r3,[pc]; bx r3` clobbers r3, the 4th argument, which the wrappers passed on:
- Inclement, Scorched Silver, TRE Johto: `CreateMonWithEVSpreadNatureOTID` (nature in r3: a wrapper-address byte; a nature >= 25 can hang).
- Seaglass, Lazarus, Super MarioMon: `CreateFacilityMon` (otID in r3 replaced by the wrapper address).
- Elite Redux: `CreateMonWithEVSpreadNatureOTID` (nature in r3, stored with SetMonData(NATURE)).
Fix: `em/tools/x2.py` `hook_site(..., "wrap16")` (16/18 displaced bytes; X2's conditional-branch relocation kept) and
`hook_bytes(addr, target, n, "wrap16")`: push {r3}; ldr r3,[pc,#8]; mov ip,r3; pop {r3}; bx ip; nop; .word target (K1/H3's hook).
`x3/tools/k1.py`: Elite Redux uses K1's own `hook_site16`.

## 2. POOL species through the hack's own table (Ghost Grey, Vega, Odyssey)
`fr/tools/h2.py` `species_map()` / `remap_party()`: every baked POOL set (REMATCH-POOL teams; Ghost Grey's FACILITYHACKMONS-POOL
Trainer Tower pool) names its species through the hack's own species-name table (`tools/romdata.py`, which LIVE already reads).
A FireRed species the hack does not have becomes one of the strongest quarter of the hack's own species by base-stat total,
picked by a SHA-1 of "<hack>/<FireRed name>", no repeat in a party, ability slot 0. Moves and items keep their ids (no id
differs by name in these three hacks). LIVE builds are unchanged.

## Gate (`tools/pkg_live.py`, through slot2)
K3's proofs (singles, pairs, LIVE/POOL/mixed sets forward and reverse, plain and Un-Nerf, with LEVEL255/EVTOTAL) plus:
every add-on = K3's byte for byte, except the add-ons fixed here, which must differ from K3's only inside their own sites;
the 16-byte hook bytes; a unicorn run (`../../rematch/hook16/hook16_test.py`) of each fixed hook on the single add-on
(entry keeps r0-r3/lr/sp/stack; trampoline = the plain hack's own prologue); K3's 8-byte hook failing the same entry check;
for the remapped hacks every packed species id names that species in the hack's table or a stated replacement.
Logs: `em/pkg.log` (inclement, lazarus, seaglass), `em/pkg-<hack>.log` (scorched-silver, tre-johto, super-mariomon),
`x3/pkg.log` (elite-redux), `fr/pkg.log` (ghost-grey, vega, odyssey). Per hack: `<fam>/out/hacks/<hack>/{addons/addons.json,
caps-signatures.json,gate.json}`. Family files `<fam>/out/caps-signatures.json` and `addons-index.json` hold the rebuilt hacks only.
