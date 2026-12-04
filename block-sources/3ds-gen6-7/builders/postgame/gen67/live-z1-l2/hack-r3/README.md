UNTESTED DRAFT (2026-12-03, is2l v1.0.4 quant14, lane R3-rom-g67hacks): built and proven by SHA-1 and the unicorn harness only; nothing played, emulated with a ROM or run on a device. Keep a backup of your save.

# Gens 6-7 hacks: REMATCH, REMATCH-POOL, REMATCH+LEVEL255 (+POOL) with LEVEL255, EVTOTAL, FACILITY255, FACILITYHACKMONS (+POOL)

Supersedes `../hack-z1` (left untouched). Same recipe, same add-on shapes, now for all ten hacks with REMATCH:
Rutile Ruby, Star Sapphire, Rising Ruby, Sinking Sapphire (OR/AS 1.0 own code), Xtreme Yang X, Rav Yin Y (X/Y 1.0 own code),
Nova Sun, Umbra Moon, Supernova Sun, Penumbra Moon (S/M/US/UM 1.0 retail code).

## How REMATCH is done on a hack
The retail Gens 6-7 REMATCH (`../tools/post67.py` rematch6 + clamp6, `../tools/rematch7.py` + the Gen 7 trainer-id clamp, LIVE
placement in `../z1/livez1.py`) is run unchanged, with the hack's own RomFS files as the source wherever the hack replaces one:
- Gen 6: trainer data and parties (X/Y a/0/3/8, a/0/4/0; OR/AS a/0/3/6, a/0/3/8), zone scripts (a/0/1/2, a/0/1/3), and any text
  GARC the hack ships. The leaders' retail trainer ids and zone battle calls are checked in the hack's own scripts (one battle call
  per Gym Leader, every League call found), as in retail. The trainer-id clamp literals are located in the hack's own code.bin.
- Gen 7: the four hacks are no longer copies of the retail add-ons. They are built from their own trainer data, parties, classes
  (a/1/0/4-7), zone scripts (a/0/8/2-3) and text (a/0/3/2...); the global script a/0/9/2 is the retail one (the hacks do not ship it).
  The roster is mapped by name and trainer class in the hack's text, as in retail.
- Patches for files the hack replaces are in `romfs_hackfile/` (apply to the hack's file, install the result in the hack's romfs/);
  the rest in `romfs_ext/` (retail file, as Azahar applies it).
- Teams: the retail game's MultiBot tables (unc-gbjp/work/rematch/out/<game>.json); the leader's own entry (class, battle type) comes
  from the hack's trainer data. LIVE (default) generates on the fly through the same Z1 runtime; POOL is the baked table.
- REMATCH and REMATCH+LEVEL255 are alternatives (install one): without LEVEL255 every round is level 100; with it the ladder
  100, 100, 150, 200, 250, 255, then 255.

## Supernova Sun / Penumbra Moon (update v1.2)
The q7 base folder carries the v1.2 a/0/9/2 patch in romfs_ext/ and the v1.0 one in romfs_ext-for-v1.0/. REMATCH changes a/0/9/2
and the language text GARCs the update replaces, so each REMATCH add-on of these two does the same: romfs_ext/ = v1.2,
romfs_ext-for-v1.0/ = v1.0 (built in out-hack/builds-v10 with R3_HACK_V10=1). Which one a player needs is the open run question
already listed (v1.0 code with the v1.2 a/0/9/2).

## Switches
- In source: `../tools/post67.py` ENABLED / REMATCH table / `REMATCH_TEAMS_MODE`, `FACILITY_SETS_MODE` (env Z1_TEAMS_MODE,
  Z1_SETS_MODE); `tools/hacks67.py --blocks` picks blocks per build; `HACK_BLOCKS` lists the accepted ones.
- As add-ons: out-hack/addons/hack-<name>/<ADDON>/<title id>/ with addons.json per hack (round 7 shape: requires, conflicts,
  from/to build, livegen, proofs) and out-hack/addons/index.json.

## Files
- build-r3.sh (run through slot2), build-r3.log, DONE-r3
- tools/hacks67.py, tools/addons_hack.py, tools/finish_hack.py, tools/check_builds_r3.py
- caps-signatures.json: live-z1's retail rows + the hack rows (LERFH and R builds, LIVE and POOL, with_level255 false for the R rows)
- out-hack/SHA1SUMS, logs/check_*.json (harness results), cache-r7/ (rematch7 cache, content-keyed)

## What a run must confirm (beyond ../README.md)
- The hacks' leaders accept the rematch hook in their own scripts (the build checked the call shapes only).
- Gen 6 hacks: trainer ids above the hack's count in every other path.
- Gen 7 hacks: the hack's class/name text for the appended trainers; the clamp raise on the hack's trainer count.
