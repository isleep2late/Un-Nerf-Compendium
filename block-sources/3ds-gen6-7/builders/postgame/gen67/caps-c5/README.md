**UNTESTED DRAFT (2026-12-02): written and built, never played. Do not use on a save you care about; keep a backup.**

# Gens 6-7 Un-Nerf caps: level 255 (LEVEL255) and no 510 EV total (EVTOTAL)

Games: X, Y, Omega Ruby, Alpha Sapphire, Sun, Moon, Ultra Sun, Ultra Moon, each at 1.0 and at the update the gen67 line covers (X/Y 1.5, OR/AS 1.4, S/M 1.2, US/UM 1.2). Built on top of the newest gen67 build, `../out-q7/azahar-mods/all` (Un-Nerf + post-game, variant `all`), which is not changed.

## The two blocks

The recipe is `tools/caps67.py`. Near the top:

```
ENABLED = [
    "LEVEL255",
    "EVTOTAL",
]
```

Both are on by default. To leave one out, comment out its line (put `#` in front) and run `python3 tools/caps67.py --out <folder>`. Each block is also proven alone (outputs below).

### LEVEL255

- Maximum level 255. Experience is a 32-bit number in these games, so every curve fits up to 255 (largest: Fluctuating, 52,728,772 at 255). No curve is cut short.
- Past level 100 each curve keeps its own formula: Medium Fast n^3, Fast 4n^3/5, Slow 5n^3/4, Medium Slow 6n^3/5 - 15n^2 + 100n - 140, Fluctuating n^3 (n/2 + 32) / 50. Erratic's formula n^3 (160 - n) / 100 peaks at level 120 and then goes down, which would break levelling; past 120 it keeps the factor it had at 120: n^3 x 40 / 100 (still the cheapest curve, as at 100). This is my choice and the owner can pick another.
- Growth table: the RomFS growth GARC (`a/2/1/7` in X/Y, `a/1/9/4` in OR/AS, `a/0/1/6` in S/M/US/UM) gets 256 entries per curve instead of 101 (a `romfs_ext` BPS). The build checks the formulas give the retail table exactly for levels 2-100.
- code.bin: the growth buffer (allocation, clear, copy and, in Gen 7, the file read size) grows from 404 to 1024 bytes; the clamps at 100 become 255 in: growth table read, experience for a level, next level, level from experience (the loop counter no longer wraps at 256), the experience maximum (set experience, add levels), add levels (Rare Candy), party level change, and the Rare Candy "can be used" check.
- Battle CRO (`DllBattle.cro` / `Battle.cro`): the battle level-up loop, experience for the battlers and for Exp. Share, and the experience message check go from 100 to 255.
- Left as retail: wild, trainer, gift and battle-facility levels (Pokemon creation still clamps at 100, battle rules still set 50/100). Gen 6 Day Care experience goes through the patched experience maximum (the Gen 7 Nursery gives no experience). Level-up moves and level evolutions need no change (levels only go up).

### EVTOTAL

- The 510 total is lifted to 65535 (in practice the per-stat limit, 252 x 6 = 1512, is the only limit). The per-stat maximum stays 252 and the vitamin per-stat cap stays 100.
- code.bin: the EV setter that EV gains go through, the bag "can this item be used" check, the vitamin / wing amount. X/Y/OR/AS 1.0 and X/Y 1.5 also have a Pokemon check that compares the total; the Un-Nerf already raised it to 1530, so it is left as it is (OR/AS 1.4 have no Un-Nerf code, so it is raised there).
- X/Y/OR/AS CROs: battle EV gain total (`DllBattle.cro`), field item use (`DllField.cro`, every load of 510), Super Training menu (`DllSparringMenu.cro`, every load of 510).
- S/M/US/UM CROs: battle EV gain total (`Battle.cro`), Poke Pelago Isle Evelup (`Resort.cro`), the stat item screen (`StatusUpper.cro`).
- EV-lowering berries are untouched and keep working. Gen 6-7 have no mints or Poke Jobs.
- Left as retail: trainer Pokemon EV spreads (510 split), and a text-colour check in `WazaOmoidasi.cro` (display only).

## Outputs (`out-caps/`)

Same layout as `../out-q7/azahar-mods/all`: `<variant>/<version>/<title id>/exefs/code.ips` and `romfs_ext/...`. Copy a title folder into Azahar's mods folder.

| Folder | Blocks |
|---|---|
| `both` | LEVEL255 + EVTOTAL |
| `level` | LEVEL255 only |
| `ev` | EVTOTAL only |
| `neither` | none: a byte-identical copy of the q7 output |

The CRO patches are merged with the Un-Nerf's own CRO patches where they exist (OR/AS 1.0 `DllBattle.cro`, S/M and US/UM 1.0 and S/M 1.2 `Battle.cro`): one `.ips` per file, made against the retail file the game loads (the update's file for update versions).

## Gate (build only, nothing played)

`build-caps.sh` (run through slot2), log `build-caps.log`: 16 builds per variant, 0 refused; `check_caps.py` applied every output to copies of its clean code, CROs and growth GARC: 64 outputs, 0 failures (each signature row has the patched bytes when its block is in, the retail bytes when not; no other code byte differs from q7; the growth GARC reads back 256 entries per curve matching the formulas; `neither` equals q7). SHA-1 of every file: `out-caps/SHA1SUMS`.

## For is2l detection

`caps-signatures.json`: one row per changed word, per game, revision and block: `where` (`exefs/code.bin`, `romfs/<file>`), `offset` (file offset), `address` (running address for code.bin; CROs load at a runtime address, so none), `retail_hex`, `patched_hex`, `what`. A game has LEVEL255 when its code.bin rows for LEVEL255 read the patched bytes, and EVTOTAL likewise.

## Not done

- Hacks (the six Gen 6 hacks and the four Gen 7 same-code hacks): the gen67 recipe carries only their code.bin, and both blocks also need RomFS files (growth GARC, CROs) that the hacks replace and the recipe does not carry.
- To check on a real game: levelling past 100 in battle, with Rare Candy and in the Day Care; the summary experience bar past 100; stats at 255; EVs past 510 from battle, vitamins, wings, Super Training and Isle Evelup; the growth file read in Gen 7 with the larger size.
