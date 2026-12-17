# Gen 5 - Black / White / Black 2 / White 2: Poke Transfer HM refusal removed (UNTESTED BETA add-on)

An **add-on** that applies **after** the main Un-Nerf patch of `../gen5_bw/` or `../gen5_bw2/`. It lets Poke Transfer
(the Poke Transfer Lab) take Pokemon that know an HM move from a Gen 4 game (Diamond / Pearl / Platinum and
HeartGold / SoulSilver). **UNTESTED**: no real transfer has been made with it; the proof is static only.

## Input: the Un-Nerf default output, not the clean dump

Apply the main Gen 5 patch first, then this one. The input of each add-on is exactly the output of the current
default patch (the `result` in `../SHA1SUMS-unc-default.txt`):

| game | main patch first | add-on input SHA-1 / CRC32 (= main patch output) | add-on | output SHA-1 / CRC32 |
|---|---|---|---|---|
| Black | `gen5_bw/Black_UnNerf.xdelta` (or its `bps/` forms) | `27270783dd8c7bb5044cd4674eb74334e9cf20bc` / `D76D6E7B` | `Black_PokeTransferHM.xdelta`, `bps/Black_PokeTransferHM.bps` | `7513e1069e5b3f096cdec97195aeb06bffc8c932` / `1C237187` |
| White | `gen5_bw/White_UnNerf.xdelta` | `5aa46f83a437a1248a75eb3c903c9125eb447fd3` / `63E8F0EE` | `White_PokeTransferHM.xdelta`, `bps/White_PokeTransferHM.bps` | `571110f2cc948e71f01a22a938e038ab7f693a4e` / `A43BAFCB` |
| Black 2 | `gen5_bw2/Black2_UnNerf_Pokestar.xdelta` | `d51c45e43ac5fbb4e7bdaad8e872e05126175f83` / `37053D15` | `Black2_PokeTransferHM.xdelta`, `bps/Black2_PokeTransferHM.bps` | `0d1751773710c6261b351d60e08ae098703741c9` / `09F02007` |
| White 2 | `gen5_bw2/White2_UnNerf_Pokestar.xdelta` | `1db6b909b9662a74a57afa09606738fcb8723e70` / `8F200FFC` | `White2_PokeTransferHM.xdelta`, `bps/White2_PokeTransferHM.bps` | `33679d50e590d42845c6389ee6d67d9615b85aff` / `B1D512EE` |

The clean dumps these chains start from are the ones named in `gen5_bw/README.md` and `gen5_bw2/README.md`. Sizes do
not change (Black / White 268435456 bytes, Black 2 289750308, White 2 289410852).

`xdelta3 -d -s "<Un-Nerf output>.nds" Black_PokeTransferHM.xdelta out.nds`, or any BPS patcher with the `bps/` file.

## What it changes

The HM check does not run in the Gen 5 game. Poke Transfer sends a small program (`dl_rom/child_r_eng.srl`) to the
Gen 4 DS by Download Play, and that program decides which Pokemon may go. The add-on decompresses its ARM9, turns
the two instructions that set the "knows a hidden move" result into no-ops (one for the HeartGold / SoulSilver HM
list, one for the Diamond / Pearl / Platinum list), recompresses it and puts it back in place. Nothing else in the
ROM changes.

Still refused, as before: Eggs, the Spiky-eared Pichu, Bad Eggs and species above 493.

**Held items are unchanged**: they were never a reason to refuse a Pokemon. As in the retail game, the item goes into
the Gen 4 Bag and the Pokemon transfers without it.

## Download Play signature: needs FlashMe or an emulator

The program sent by Download Play carries Nintendo's RSA signature, and the patched program no longer matches it. An
unmodified DS / DS Lite / DSi firmware refuses the download. This works only when the Gen 4 side runs on a DS with
firmware that skips the check (for example FlashMe) or on an emulator that does not verify Download Play signatures.
Any change to Poke Transfer has this limit.

## Tested and untested

- Static: disassembly of the decompressed program and its messages; each patched pattern is found exactly once.
- Diff check: in each output every byte outside the transfer program equals the input; inside its decompressed ARM9
  only the two patched words and the compressed-end word changed.
- Every add-on here re-applies to its stated input and gives the stated output.
- **UNTESTED**: a real transfer (needs two DS instances, a Gen 4 save and Download Play).
