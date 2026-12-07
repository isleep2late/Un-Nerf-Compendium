import os
import re
import subprocess
import sys

CENTERS = ["Viridian", "Pewter", "Cerulean", "MtMoon", "RockTunnel", "Lavender", "Vermilion",
           "Celadon", "Saffron", "Fuchsia", "Cinnabar"]
SPOT = (12, 4)
HERE = os.path.dirname(os.path.abspath(__file__))


def patch_center(tree, name):
    m = name + "Pokecenter"
    up = m.upper()
    obj = os.path.join(tree, "data/maps/objects", m + ".asm")
    s = open(obj).read()
    if "UNC_DELIVERY" in s:
        return
    last = [l for l in s.splitlines() if l.strip().startswith("const_export")][-1]
    s = s.replace(last + "\n", last + "\n\tconst_export %s_UNC_DELIVERY\n" % up, 1)
    lastobj = [l for l in s.splitlines() if l.strip().startswith("object_event")][-1]
    s = s.replace(lastobj + "\n", lastobj + "\n\tobject_event %2d, %2d, SPRITE_SCIENTIST, STAY, DOWN, TEXT_%s_UNC_DELIVERY\n" % (SPOT[0], SPOT[1], up), 1)
    open(obj, "w").write(s)
    scr = os.path.join(tree, "scripts", m + ".asm")
    t = open(scr).read()
    lines = t.splitlines()
    i = max(k for k, l in enumerate(lines) if l.strip().startswith("dw_const") and "TEXT_%s_" % up in l)
    lines.insert(i + 1, "\tdw_const %sUncDeliveryText, TEXT_%s_UNC_DELIVERY" % (m, up))
    lines += ["", "%sUncDeliveryText:" % m, "\ttext_asm", "\tfarcall UncPCDelivery", "\tjp TextScriptEnd"]
    open(scr, "w").write("\n".join(lines) + "\n")


def main(tree, flavour):
    for c in CENTERS:
        patch_center(tree, c)
    os.makedirs(os.path.join(tree, "data/events"), exist_ok=True)
    tab = subprocess.run([sys.executable, os.path.join(HERE, "gen_table.py"), flavour], capture_output=True, text=True, check=True).stdout
    open(os.path.join(tree, "data/events/unc_pc_events.asm"), "w").write(tab)
    open(os.path.join(tree, "engine/events/unc_pc_events.asm"), "w").write(open(os.path.join(HERE, "unc_pc_events.asm")).read())
    mm = os.path.join(tree, "main.asm")
    s = open(mm).read()
    if "unc_pc_events" not in s:
        s = s.rstrip("\n") + "\n\n\nINCLUDE \"engine/events/unc_pc_events.asm\"\n"
        open(mm, "w").write(s)


main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "rb")
