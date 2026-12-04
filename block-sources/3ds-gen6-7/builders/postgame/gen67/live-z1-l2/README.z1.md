UNTESTED DRAFT - Gens 6-7 LIVE (on-the-fly) REMATCH teams and FACILITYHACKMONS sets, placed (lane Z1-gen6-7-live, is2l v1.0.4 quant10, 2026-12-02). Nothing here was played, emulated with a ROM or run on a device.

# What this folder is
A copy of `../live-w4` (rounds 7-9 recipe for X, Y, Omega Ruby, Alpha Sapphire, Sun, Moon, Ultra Sun, Ultra Moon, 16 revisions;
W4's README is kept as README.w4.md) in which **LIVE is placed and is the default** for REMATCH and FACILITYHACKMONS; POOL (the
baked tables) is the variant. `hack-z1/` does the same for the ten hacks (FACILITYHACKMONS; the hacks have no REMATCH block).

Switch: top of `tools/post67.py`, `REMATCH_TEAMS_MODE` / `FACILITY_SETS_MODE` = "LIVE" | "POOL"
(the environment variables `Z1_TEAMS_MODE` / `Z1_SETS_MODE` override them; build-post.sh builds both).

# Where the generator goes (route b: a new region mapped by exheader segment growth)
Format rule relied on: a 3DS title's code set is text | rodata | data at the exheader's addresses; the loader copies
`data.size` bytes of code.bin to `data.address` and gives the process `(data.size + bss_size)` rounded up to pages of RW memory.
Growing the data segment maps file-backed memory right after the old .bss, and no existing address moves. The old .bss range
becomes explicit zero bytes (RLE records in code.ips). Route (a) was not possible: the text page tail has 4-2,100 B free (W4).
Route (c) was not taken: CRO growth depends on ro and heap behaviour that only a run shows.

- **Region R**, per revision: the first ARM-immediate address one page past the old .bss end. X/Y 0x670000, OR/AS 0x6B0000,
  S/M 0x6B0000, US/UM 0x6E0000.
  - 6 pages, in order: the livegen 3DS blob (8,280 B), the Z1 runtime (`z1/live67.s`, 924/960 B), the game's livegen table,
    and the REMATCH params (40 B).
  - The page before R is the RW set cache.
- **crt0 start replaced.** The data segment is execute-never, so the crt0 start (entry point 0x100000, 18 words) is replaced:
  - svcDuplicateHandle(0xFFFF8001), then svcControlProcessMemory(handle, R, R, 0x6000, MEMOP_PROT, R|X), then the 8 original crt0 calls.
  - The original first call, the game's own .bss clear, is redundant: the .bss bytes are now zeros in the file.
  - svc 0x70 is added to the exheader kernel caps, in the ACI and in the access descriptor's copy.
- **Two exheaders**, because the loaders size the code buffer differently. The same code.ips serves both.
  - `exheader.bin` (Azahar `load/mods/<tid>/exheader.bin`): data unchanged, bss_size grown over the gap and the region.
    Azahar maps .bss from the code buffer, and its IPS can write there. This was checked in the local Azahar-derived source
    (`src/core/loader/ncch.cpp`, `src/core/file_sys/patch.cpp`, `ncch_container.cpp`).
  - `luma/exheader.bin` (Luma3DS `luma/titles/<tid>/exheader.bin`): data.size grown through the region, bss 0.
    For Luma, `exefs/code.ips` goes to `luma/titles/<tid>/code.ips`.
- **Extra application memory** (code set):

  | Revision | Extra bytes |
  |---|---|
  | X/Y 1.0 | 86,016 |
  | X/Y 1.5 | 69,632 |
  | OR/AS | 28,672 |
  | S/M 1.0 | 77,824 |
  | S/M 1.2 | 69,632 |
  | US/UM 1.0 | 73,728 |
  | US/UM 1.2 | 65,536 |

# Hooks
Each hook was found by masked signature from the X 1.0, S 1.0 and S 1.2 references, then verified by content (`z1/livez1.py locate()`).

**RNG** (one draw per generation):
- Gen 6 calls `GlobalRand(max)` with max 0xFFFFFFFF. X 1.0 0x172390: a lazily seeded global MT19937, then MT_Next(global, max).
- Gen 7 calls `Rand64()` and takes the low word. S 1.0 0x3E9F7C: the GflUse global SFMT-19937, then Next64.

**REMATCH.** The hook replaces the `bl <party builder>` right after the trpoke read.
- X 1.0 0x429810 `bl 0x429184` (format-3 path): trainer id in r7, trdata in r1 (count byte at +3 for X/Y, +7 for OR/AS), buffer in r2.
- S 1.0 0x41EDA0 `bl 0x41E1CC`: trainer id in r5, buffer in r2.

For a REMATCH id:
- the theme is the leader's type (mixed for the Champion);
- the size is the trainer's count (Gen 7: 6);
- the records are rewritten in place, and **the level is kept from the baked record, which is the ladder level**;
- then the original builder runs with every register as it was.

**FACILITYHACKMONS.**
- Gen 7: the entry of the archive read `read(r0, r1, archive, file, [sp] buffer)` (S 1.0 0x15EC08).
- Gen 6: the entry of the file helper `ReadFile(heap, archive, file, buffer)` (X 1.0 0x1DBBA8), plus the two inline set reads
  (X 1.0 0x1DBCCC and 0x1D18F8 on archive 0xCD; OR/AS on 0xB8).

The sets archives are X/Y 0xCB/0xCD, OR/AS 0xB6/0xB8, S/M 0x115/0x117 and US/UM 0x119/0x11B. A set read from one of them works like this:
- it is answered from a 64-entry RAM cache keyed by (archive, set number);
- on a miss, the set is generated into the cache (mode 1, size 1, item clause);
- so the preview, the duplicate checks and the battle all read the same set (the W3 idea).

Reads of other archives run the original function; its first instruction is moved into the runtime. If a generation fails, the
baked pool set in the file is used.

# Gen 6 REMATCH defect, found and fixed (POOL and LIVE)
Gen 6 trainer loaders do "id == 0 or id >= N: id = 1", with N a literal:
- X/Y: N = 614 (0x266), in 6 literal words read by 8 loads (for example X 1.0 0x4294B8);
- OR/AS: N = 950 (0x3B6), in 5 words read by 8 loads.

REMATCH ids start at 785 (X/Y) and 950 (OR/AS), so in the shipped POOL add-ons every Gen 6 rematch loaded trainer 1.
The literals are raised to the new last id + 1. No other code reads those words (checked).

# Build gate
- `build-post.sh` (through slot2) builds 19 mixes × 16 revisions: 11 LIVE mixes, 6 POOL mixes, and 2 mixed ones (REMATCH LIVE with
  FACILITYHACKMONS POOL, and the reverse).
- It makes the add-ons with proofs (singles, pairs, full set, both orders) for LIVE and POOL.
- `z1/check_builds.py` runs `z1/harness_z1.py` (unicorn) on the built code.bin of the LIVE trees.
- `build-extra.sh` makes the retail LEFH builds (no REMATCH) for the Gen 7 hack proofs.
- `hack-z1/build-hack.sh` does the same for the hacks.
- Results: build-post.log, build-extra.log, hack-z1/build-hack.log, z1/logs/, and the lane report.

# What a run must confirm
- Luma3DS accepts `exheader.bin` with the grown data segment and the added svc 0x70 (no ACI/access-descriptor signature check),
  and applies the IPS into the larger mapped buffer.
- Azahar accepts the override and the grown .bss.
- svcControlProcessMemory(MEMOP_PROT, R|X) on the process's own data-segment pages succeeds on hardware. If it does not, the first
  hook call faults.
- The game still fits its heap with the extra 28-86 KB of code-set memory.
- Gen 6 accepts trainer ids above the retail count in every other path (flags, records indexed by trainer id).
- Battle Maison / Battle Tree: the cache keeps a set for the session only. After a reset or a resumed streak, the same set number is
  generated again, so it is a new set.
- Hacks that change species data (for example the Xtreme-Yang / Rav-Yin Maison) get sets from the retail game's livegen table.
