import os, shutil, subprocess, sys
up, ov = sys.argv[1], sys.argv[2]
B = os.path.dirname(os.path.abspath(__file__))
CENTERS = ["Viridian", "Pewter", "Cerulean", "MtMoon", "RockTunnel", "Lavender", "Vermilion",
           "Celadon", "Saffron", "Fuchsia", "Cinnabar"]
for name in CENTERS:
    m = name + "Pokecenter"
    for rel in ("data/maps/objects/%s.asm" % m, "scripts/%s.asm" % m):
        if not os.path.exists(os.path.join(ov, rel)):
            os.makedirs(os.path.dirname(os.path.join(ov, rel)), exist_ok=True)
            shutil.copy(os.path.join(up, rel), os.path.join(ov, rel))
    p = os.path.join(ov, "data/maps/objects/%s.asm" % m)
    L = open(p).read().split("\n")
    if not any("UNC_PCEVENTS" in l for l in L):
        objs = [k for k, l in enumerate(L) if l.strip().startswith("object ")]
        i = objs[-1]
        L[i+1:i+1] = ["IF DEF(UNC_PCEVENTS)", "\tobject SPRITE_SCIENTIST, 12, 4, STAY, DOWN, %d" % (len(objs) + 1), "ENDC"]
        open(p, "w").write("\n".join(L))
    p = os.path.join(ov, "scripts/%s.asm" % m)
    L = open(p).read().rstrip("\n").split("\n")
    if not any("UNC_PCEVENTS" in l for l in L):
        s = next(k for k, l in enumerate(L) if l.strip().endswith("_TextPointers:"))
        i = s + 1
        while L[i].strip().startswith("dw "):
            i += 1
        L[i:i] = ["IF DEF(UNC_PCEVENTS)", "\tdw %sUncDeliveryText" % m, "ENDC"]
        L += ["", "IF DEF(UNC_PCEVENTS)", "", "%sUncDeliveryText:" % m, "\ttext_asm", "\tfarcall UncPCDelivery", "\tjp TextScriptEnd", "ENDC"]
        open(p, "w").write("\n".join(L) + "\n")
os.makedirs(os.path.join(ov, "data/events"), exist_ok=True)
os.makedirs(os.path.join(ov, "engine/events"), exist_ok=True)
tab = subprocess.run([sys.executable, os.path.join(B, "gen_table.py"), "rb"], capture_output=True, text=True, check=True).stdout
open(os.path.join(ov, "data/events/unc_pc_events.asm"), "w").write(tab)
s = open(os.path.join(B, "unc_pc_events.asm")).read()
s = s.replace("wCurSpecies", "wcf91").replace("wCurEnemyLevel", "wCurEnemyLVL")
open(os.path.join(ov, "engine/events/unc_pc_events.asm"), "w").write(s)
p = os.path.join(ov, "constants.asm")
s = open(p).read()
if "UNC_PCEVENTS" not in s:
    s = s.rstrip("\n") + "\nDEF UNC_PCEVENTS EQU 1\n"
    open(p, "w").write(s)
p = os.path.join(ov, "main.asm")
s = open(p).read().rstrip("\n")
if "unc_pc_events" not in s:
    s += "\n\nIF DEF(UNC_PCEVENTS)\nINCLUDE \"engine/events/unc_pc_events.asm\"\nENDC\n"
    open(p, "w").write(s)
