UNTESTED DRAFT (2026-12-02, is2l v1.0.4: lane E3 quant7, copied and changed by lane Z1-gen6-7-live quant10): built and proven by SHA-1 only; nothing played or emulated. Keep a backup of your save.

# Gens 6-7 hacks: LEVEL255, EVTOTAL, FACILITY255, FACILITYHACKMONS add-ons

The ten hacks the gen67 line covers, each with its own add-on set over its q7 hack folder (out-q7/azahar-mods/all/hack-<name>).
Recipe: tools/hacks67.py (round 6 caps67.py and round 7 post67.py used as libraries, unchanged), tools/addons_hack.py,
tools/finish_hack.py, build-hack.sh (run through slot2). REMATCH is not part of this set (lane scope; Gen 7 REMATCH is not written).

Layout: out-hack/addons/hack-<name>/<ADDON>/<title id>/ and out-hack/addons/hack-<name>/addons.json; index out-hack/addons/index.json.
- exefs/code.ips: the hack's code (Gen 6: the hack's own code.bin; Gen 7: the retail v1.0 code the hack runs). IPS records are disjoint: any order.
- romfs_ext/<path>: a RomFS file the hack does NOT replace (retail file; Azahar applies it as usual).
- romfs_hackfile/<path>: a file the hack DOES replace. Apply it to the hack's own file and install the result as a full file in the hack's romfs/.
  Azahar's romfs_ext would try it on the retail file and its CRC check would refuse it.
- FACILITY255 requires LEVEL255. Proofs: every single, LEVEL255+FACILITY255, LEVEL255+EVTOTAL, EVTOTAL+FACILITYHACKMONS and the full set,
  both orders, each matched the source build (Gen 6: out-hack/builds/<mix>; Gen 7: the retail post-c7 build, re-proved on the hack folder).

Per hack:
| Hack | Base | Files the hack replaces that a block touches | What that means |
|---|---|---|---|
| Xtreme-Yang X, Rav-Yin Y | X / Y 1.0, own code | Battle Maison sets and trainers (a/2/0/3-a/2/0/6) | FACILITYHACKMONS is merged into the hack's own Maison files (its trainer list keeps the hack's classes and counts; the sets become the pool). The rest as retail. |
| Rutile Ruby, Star Sapphire | OR / AS 1.0, own code | none | code rows located in the hack's own code; RomFS add-ons are the retail-file ones. |
| Rising Ruby, Sinking Sapphire | OR / AS 1.0, own code | DllField.cro | EVTOTAL's four DllField literals are patched in the hack's own DllField.cro (romfs_hackfile). |
| Nova Sun, Umbra Moon, Supernova Sun, Penumbra Moon | S / M / US / UM 1.0 code (same code as retail) | none | the retail v1.0 add-ons, copied and re-proved on the hack folder. |

No hack's own change to the same tables makes a block meaningless: every code row was found once in each Gen 6 hack's code (27 LEVEL255,
9 EVTOTAL, 4 FACILITY255 rows, as in retail); the only already-lifted value is the Un-Nerf's own 1530 EV check, left as is (as in retail).

Signatures: caps-signatures.json = post-c7's 674 rows + 412 hack rows (revision hack-<name>). code.bin rows carry `address` (live detection).

# Lane Z1 changes (quant10)
- FACILITYHACKMONS is **LIVE** by default: sets are generated on the fly (livegen) through the Gen 6 hack's own code (hook sites found in
  each hack's code.bin: helper entry + two inline reads, as in retail X/Y 1.0 and OR/AS 1.0), with the RAM cache so the set shown equals
  the set fought. See ../README.md. Gen 7 hacks reuse the retail v1.0 LIVE add-ons (same code), re-proved on the hack folder.
- FACILITYHACKMONS-POOL is the baked-pool variant (the previous add-on).
- LIVE add-ons carry `exheader.bin` (Azahar) and `luma/exheader.bin` (Luma3DS): the retail base game's exheader with the grown
  data segment and svc 0x70 (the hacks' code has the retail segment layout; checked in code-q2/meta.json).
- Builder: build-hack.sh (needs ../out-post and ../build-extra.sh first). Tools use ../tools/post67.py (lane Z1 copy).
