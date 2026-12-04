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
