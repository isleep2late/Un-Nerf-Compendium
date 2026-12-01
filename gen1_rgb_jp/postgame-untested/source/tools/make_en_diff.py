import difflib, os, subprocess, sys

NEW_FILES = ["engine/battle/unnerf_battle_moves.asm", "engine/pokemon/unnerf_add_mon_moves.asm", "engine/unnerf_side_grass.asm", "engine/unnerf_side_grass_sets.asm", "engine/unnerf_postgame_tables.asm", "engine/unnerf_regen.asm", "engine/unnerf_regen_tables.asm", "engine/unnerf_glitch.asm", "engine/unnerf_glitch_consts.asm", "engine/unnerf_glitch_tables.asm", "engine/unnerf_missingno_consts.asm", "engine/unnerf_missingno_tables.asm", "data/events/unnerf_bills_hidden_objects.asm", "engine/unnerf_flag_guard.asm", "home/unnerf_missingno.asm", "home/unnerf_regen.asm", "data/maps/objects/SSAnneUnNerf.asm", "home/unnerf_oak.asm", "macros/unnerf.asm", "scripts/OaksLabUnNerf.asm", "scripts/VermilionDockUnNerf.asm"]

def make(base, tree, listing=None):
    files = subprocess.check_output(["git", "-C", listing or base, "ls-files"], text=True).split("\n")
    files = sorted(set(f for f in files if f) | set(NEW_FILES))
    out = []
    for f in files:
        a = os.path.join(base, f)
        b = os.path.join(tree, f)
        if f.endswith((".png", ".blk", ".bst", ".2bpp", ".1bpp", ".pic", ".bin", ".rle", ".gbcpal", ".tilemap", ".attrmap", ".lz", ".pal", ".tilecoll", ".wav")):
            if os.path.exists(a) and os.path.exists(b):
                assert open(a, "rb").read() == open(b, "rb").read(), f
            continue
        x = open(a, encoding="utf-8", errors="surrogateescape").read().splitlines(True) if os.path.exists(a) else []
        y = open(b, encoding="utf-8", errors="surrogateescape").read().splitlines(True) if os.path.exists(b) else []
        if x == y:
            continue
        d = list(difflib.unified_diff(x, y, "/dev/null" if not x else "a/" + f, "b/" + f, n=3))
        out.append("diff --git a/%s b/%s\n" % (f, f))
        for line in d:
            out.append(line if line.endswith("\n") else line + "\n\\ No newline at end of file\n")
    return "".join(out)

if __name__ == "__main__":
    sys.stdout.write(make(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None))
