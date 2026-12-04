UNTESTED DRAFT - Gens 6-7 Un-Nerf post-game blocks, LIVE/POOL switch (lane W4-gen6-7, is2l v1.0.4 quant9, 2026-12-02). Nothing here was played, emulated with a ROM or run on a device.

# What this folder is
A copy of `../post-e1` (rounds 7-8 recipe: LEVEL255, EVTOTAL, REMATCH, FACILITY255, FACILITYHACKMONS for X, Y,
Omega Ruby, Alpha Sapphire, Sun, Moon, Ultra Sun, Ultra Moon) with two changes in `tools/post67.py`:

1. **LIVE / POOL sub-switch** (top of `tools/post67.py`):
   `REMATCH_TEAMS_MODE = "POOL"` and `FACILITY_SETS_MODE = "POOL"`.
   - POOL = the baked teams/sets of rounds 7-8, exactly as before.
   - LIVE = the on-the-fly generator (`unc-gbjp/work/rematch/livegen`, 3DS ARM blob) called at battle start.
     **LIVE cannot be placed in Gens 6-7 (see "No room for LIVE"), so POOL is the default for every game here.**
     Setting LIVE stops the build with the number of bytes that are missing.
2. **REMATCH fix for Sun, Moon, Ultra Sun, Ultra Moon: the trainer-id clamp.** All nine trainer-data loaders in
   code.bin do "if id == 0 or id > retail max: id = 1" (Sun 1.0, for example, 0x41ED34: `cmp r5,#0x1E4; bls ...; mov r5,#1`).
   The rematch trainers are appended after the retail ids (Sun/Moon 485+, Ultra Sun/Ultra Moon 653+), so without this
   fix every rematch battle would load trainer 1. The REMATCH block now raises the bound at all nine sites
   (to the first encodable value at or above the last rematch id: 612 / 1136 for Sun/Moon, 780 / 1296 for Ultra Sun/Ultra Moon,
   without / with LEVEL255). These are code.bin rows, so REMATCH is now also detectable in running memory on Gen 7.
   Gen 6: Omega Ruby / Alpha Sapphire only have stripped asserts on the trainer id (no clamp); X/Y: no compare against 784/785 was found in code.bin
   (one literal 785 sits in a count switch at 0x130020, not a check). Whether Gen 6 accepts the appended ids stays a first-run check.

# No room for LIVE (why POOL stays the default)
LIVE needs, in executable memory, the generator (8,280 B) plus the hook (`live/lw4_hook.s`: 460 B Gen 7, 372 B Gen 6),
and a readable table (12,626 B Gen 6, 14,214 B Gen 7). Checked free space after the q7 build:

| Revision | Executable free (code.bin text page tail after q7's cave) | Executable missing | Largest readable free tail (rodata / data+bss) | Table missing |
|---|---|---|---|---|
| X / Y 1.0 | 4 | 8,736 | 1,768 | 10,858 |
| X / Y 1.5 | 404 | 8,336 | 2,920 | 9,706 |
| OR / AS 1.0 | 2,100 | 6,640 | 2,528 | 10,098 |
| OR / AS 1.4 | 1,636 | 7,104 | 2,528 | 10,098 |
| S / M 1.0 (and the four Gen 7 hacks) | 1,832 | 6,908 | 2,780 | 11,434 |
| S / M 1.2 | 2,088 | 6,652 | 2,716 | 11,498 |
| US 1.0 / UM 1.0 | 1,140 / 1,120 | 7,600 / 7,620 | 1,720 | 12,494 |
| US / UM 1.2 | 1,668 / 1,664 | 7,072 / 7,076 | 1,648 | 12,566 |
| Gen 6 hacks (Xtreme-Yang X, Rav-Yin Y / Rutile, Star, Rising, Sinking) | 4 / 2,100 | 8,736 / 6,640 | as their base | as their base |

code.bin cannot grow (its text, rodata and data segments are contiguous and the code uses absolute addresses), and no
CRO has a free gap of that size: the largest text-to-rodata page gap in any CRO of these games is 4,008 B.
The only route left is to **grow a CRO** (insert pages after its text segment, shift the rest, let the CRO's OnLoad
store the generator's address in the data+bss page tail of code.bin for the hook to read). Whether ro and the game's
heap accept a larger CRO is a first-run measurement, so it is not built here.

# What is ready for LIVE anyway (host-side only)
- `live/lw4_hook.s` (built: `hook7.bin`, `hook6.bin`): the hook over the call to the party builder after the trpoke read
  (Sun 1.0 0x41EDA0, `bl 0x41E1CC`; r2 = trpoke buffer, r5 = trainer id). For a REMATCH id it calls `lg_generate`
  (theme = the leader's type, mixed for the Champion, size 6, seed from the game's RNG through the callback), rewrites
  the trpoke records in place (species, item, moves, nature, natural-ability slot, IVs 31, EVs 252; level kept from the
  baked record = the ladder level) and tail-calls the original builder.
- `live/harness.py`: runs hook + the livegen 3DS ARM blob in unicorn on synthetic memory, for all 116 leaders of the
  8 games, and compares the written records with `livegen.c` (build/lgrun) plus the reference conversion; also checks
  that non-rematch ids pass through untouched and that all registers come back. Result in `live/harness.log`.
- Not identified: the game's own 32-bit RNG function and the Maison/Tree set loader (FACILITYHACKMONS LIVE hook site).

# Builds
`build-post.sh` (through slot2) builds the 11 source mixes x 16 revisions, the add-ons and the proofs, as post-e1 did.
Result (build-post.log, 2026-12-02 16:5x-17:09): 11 mixes x 16 revisions exit 0, 0 refused; 320 add-on proofs (20 per revision, both orders), 0 failures; base == q7; 80 of 96 add-ons byte-identical to post-e1, the 16 changed are Gen 7 REMATCH and REMATCH+LEVEL255 (new exefs/code.ips with the clamp rows).
Outputs: `out-post/builds/<mix>`, `out-post/addons/<game>/<rev>/addons.json`, `caps-signatures.json`, `out-post/SHA1SUMS`.
Add-ons are POOL add-ons (the default here). There is no LIVE variant to ship because LIVE cannot be placed.
