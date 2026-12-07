import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PLANTS = {
    "nomark": ("\tor [hl]\n\tld [hl], a\n\tret\n", "\tor [hl]\n\tret\n"),
    "nofull": ("\tld a, [wPartyCount]\n\tcp PARTY_LENGTH\n\tjr c, .room\n\tld hl, UncEvFullText\n\tjp PrintText\n", ""),
    "noot": ("\tld bc, NAME_LENGTH\n\tcall CopyData\n\tpop hl\n", "\tpop hl\n"),
    "unsaved": ('DEF UNC_EV_FLAGS EQUS "(wGameProgressFlagsEnd + 8)"', 'DEF UNC_EV_FLAGS EQUS "(wTileMapBackup2 + 300)"'),
    "nodvs": (".fixedDVs\n\tld a, [hli]\n\tld [de], a\n\tinc de\n\tld a, [hli]\n\tld [de], a\n", ".fixedDVs\n\tinc hl\n\tinc hl\n"),
    "nostats": ("\tld b, 0\n\tcall CalcStats\n", "\tld b, 0\n"),
}


def main(out):
    src = open(os.path.join(HERE, "unc_pc_events.asm")).read()
    os.makedirs(out, exist_ok=True)
    for k, (a, b) in PLANTS.items():
        assert src.count(a) == 1, k
        open(os.path.join(out, k + ".asm"), "w").write(src.replace(a, b))


main(sys.argv[1])
