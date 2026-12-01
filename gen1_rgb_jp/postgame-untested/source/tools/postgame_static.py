import json, os, re, sys
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import postgame_data as P
import reachcheck as C

DIRS = {"UP": (0, -1), "DOWN": (0, 1), "LEFT": (-1, 0), "RIGHT": (1, 0)}

def union_blocks():
    order, per = P.merged()
    return {m: {p: v[1] for p, v in per[m].items()} for m in order}

def union_warps():
    out = {}
    for m, (native, ws) in P.CABIN_WARPS.items():
        out[m] = [(x, y, dm, di + 1) for x, y, di, dm in ws]
    return out

def corner_tiles(H, mm, x, y):
    return H.tiles_at(mm, x, y, "ll", base_only=True) | H.tiles_at(mm, x, y, "lr", base_only=True)

def run(repo, compare_trees=()):
    R = {"repo": repo}
    H0, r0, c0, g0 = C.base(repo)
    blocks = union_blocks()
    for tree in compare_trees:
        f = P.blocks_from_tree(tree)
        for m in blocks:
            mm = H0.maps[m]
            assert list(f(m)[:mm.w * mm.h]) == mm.blocks, (tree, m)
    rep, H1, r1 = C.evaluate(repo, "union", blocks=blocks, warps_add=union_warps(), quiet=True)
    c1 = H1.cells(r1)
    new = {m: sorted(c1[m] - c0.get(m, set())) for m in c1 if c1[m] - c0.get(m, set())}
    R["new_cells"] = {m: len(v) for m, v in new.items()}
    R["native_cells"] = {m: sorted(list(p) for p in c0.get(m, set())) for m in new}
    R["union_cells"] = {m: sorted(list(p) for p in c1.get(m, set())) for m in new}
    gw = {}
    for m in {a[0] for a in P.SET_AREAS}:
        mm0 = H0.maps[m]
        gw[m] = {"G": sorted(list(p) for p in c0.get(m, set()) if H0.kind(mm0, *p) == "G"), "w": sorted(list(p) for p in c0.get(m, set()) if H0.kind(mm0, *p) == "w")}
    R["native_gw"] = gw
    kinds = {}
    for m, v in new.items():
        mm1 = H1.maps[m]
        kinds[m] = {"%d,%d" % p: H1.kind(mm1, *p) for p in v}
    R["new_cell_kind"] = kinds
    R["water_tileset"] = {m: H1.maps[m].ts in H1.WATER_TS for m in new}
    att = set()
    for m, v in new.items():
        mm = H1.maps[m]
        for (x, y) in v:
            for dx, dy in DIRS.values():
                tm, tx, ty, ft = H1.front(mm, x, y, dx, dy)
                if tm is not None and (tx, ty) in c0.get(tm.const, set()):
                    att.add((tm.const, tx, ty))
    R["attach_cells"] = sorted(list(a) for a in att)
    R["attach_kind"] = {"%s,%d,%d" % a: H0.kind(H0.maps[a[0]], a[1], a[2]) for a in att}
    R["union_all"] = {m: sorted(list(p) for p in v) for m, v in c1.items() if v}
    R["map_widths"] = {m: [mm.w, mm.h] for m, mm in H1.maps.items()}
    R["map_ids_order"] = sorted(H1.maps)
    R["objects"] = {m: [[x, y, s, mv] for x, y, s, mv in H1.maps[m].objs] for m in new}
    R["new_cell_list"] = {m: [list(p) for p in v] for m, v in new.items()}
    R["components"] = rep["new_cells"]
    R["traps"] = rep["traps"]
    R["lost"] = rep["lost"]
    R["retiled"] = rep["retiled_base_cells"]
    R["new_edges"] = rep["new_edges"]
    R["gate_break"] = rep["gate_break"]
    R["attachments"] = rep["attachments"]
    allowed_maps = set(blocks) | {"ROUTE_4", "ROUTE_11", "ROUTE_6", "SS_ANNE_B1F_ROOMS"}
    R["unexpected_maps"] = sorted(set(new) - allowed_maps)
    strip = []
    for m, d in blocks.items():
        mm0 = H0.maps[m]
        mm1 = H1.maps[m]
        for (bx, by) in sorted(d):
            for cd, tn, tc, off in mm0.conns:
                dist = {"north": by, "south": mm0.h - 1 - by, "west": bx, "east": mm0.w - 1 - bx}[cd]
                if dist != 0 or tc not in H0.maps:
                    continue
                nm = H0.maps[tc]
                if cd in ("north", "south"):
                    yy = 2 * by if cd == "north" else 2 * by + 1
                    cells = [(2 * bx, yy), (2 * bx + 1, yy)]
                    fac = [(x - 2 * off, nm.h * 2 - 1 if cd == "north" else 0) for x, _ in cells]
                else:
                    xx = 2 * bx if cd == "west" else 2 * bx + 1
                    cells = [(xx, 2 * by), (xx, 2 * by + 1)]
                    fac = [(nm.w * 2 - 1 if cd == "west" else 0, y - 2 * off) for _, y in cells]
                for (x, y), (fx, fy) in zip(cells, fac):
                    if not (0 <= fx < nm.w * 2 and 0 <= fy < nm.h * 2):
                        continue
                    t0 = H0.tiles_at(mm0, x, y, base_only=True)
                    t1 = H1.tiles_at(mm1, x, y, base_only=True)
                    a = (bool(t0 & mm0.coll), mm0.ts in H0.WATER_TS and bool(t0 & {0x14, 0x32, 0x48}))
                    b = (bool(t1 & mm1.coll), mm1.ts in H1.WATER_TS and bool(t1 & {0x14, 0x32, 0x48}))
                    if a == b:
                        continue
                    reach = (fx, fy) in c1.get(tc, set())
                    strip.append({"map": m, "block": [bx, by], "cell": [x, y], "edge": cd, "rom": a, "new": b, "neighbour": tc, "facing": [fx, fy], "facing_reachable": reach})
    R["strip_changes"] = strip
    R["strip_problems"] = [s for s in strip if s["facing_reachable"]]
    rects = []
    covered = defaultdict(set)
    for m, x0, x1, y0, y1, kind, rate in P.SET_AREAS:
        mm0 = H0.maps[m]
        mm1 = H1.maps[m]
        g = H0.ts_grass[mm0.ts]
        bad = []
        for (x, y) in c0.get(m, set()):
            if x0 <= x <= x1 and y0 <= y <= y1:
                t = corner_tiles(H0, mm0, x, y)
                if 0x14 in t or (g is not None and g in t):
                    bad.append((x, y))
        hits = []
        for (x, y) in new.get(m, []):
            if x0 <= x <= x1 and y0 <= y <= y1:
                k = H1.kind(mm1, x, y)
                if (kind == P.KIND_GRASS and k == "G") or (kind == P.KIND_WATER and k == "w"):
                    hits.append((x, y))
                    covered[m].add((x, y))
        rects.append({"map": m, "box": [x0, x1, y0, y1], "kind": kind, "native_grass_or_water_inside": sorted(bad), "new_cells_of_kind": len(hits)})
    R["rects"] = rects
    uncovered = {}
    for m, v in new.items():
        mm1 = H1.maps[m]
        if m not in {a[0] for a in P.SET_AREAS}:
            continue
        u = [p for p in v if H1.kind(mm1, *p) in ("G", "w") and p not in covered[m]]
        if u:
            uncovered[m] = u
    R["new_grass_water_outside_rects"] = uncovered
    sight = []
    for m, v in new.items():
        mm = H0.maps[m]
        p = os.path.join(repo, "data/maps/objects", mm.name + ".asm")
        t = open(p).read()
        vs = set(v)
        for mo in re.finditer(r"object_event\s+(\d+),\s*(\d+),\s*(\w+),\s*(\w+),\s*(\w+),\s*(\w+),\s*(OPP_\w+),\s*(\d+)", t):
            x, y, d = int(mo.group(1)), int(mo.group(2)), mo.group(5)
            dirs = [DIRS[d]] if d in DIRS else list(DIRS.values())
            for dx, dy in dirs:
                hit = [(x + dx * k, y + dy * k) for k in range(1, 6) if (x + dx * k, y + dy * k) in vs]
                if hit:
                    sight.append({"map": m, "trainer": [x, y], "opp": mo.group(7), "facing": d, "sees_new_cells": hit, "dist": abs(hit[0][0] - x) + abs(hit[0][1] - y)})
    R["sight"] = sight
    walkers = []
    for m, v in new.items():
        mm = H0.maps[m]
        for x, y, s, mv in mm.objs:
            if mv == "WALK":
                d = min(abs(x - a) + abs(y - b) for a, b in v)
                if d <= 5:
                    walkers.append({"map": m, "obj": [x, y], "sprite": s, "dist": d})
    R["walkers"] = walkers
    cutadj = []
    for m, v in new.items():
        mm = H1.maps[m]
        vs = set(v)
        for (x, y) in v:
            for dx, dy in DIRS.values():
                nx, ny = x + dx, y + dy
                if not (0 <= nx < mm.w * 2 and 0 <= ny < mm.h * 2) or (nx, ny) in vs:
                    continue
                b = mm.blocks[(ny // 2) * mm.w + nx // 2]
                if b in P.CUT_SOURCE_BLOCKS and (nx, ny) not in c0.get(m, set()) and (m, b) not in P.CUT_ALLOWED:
                    cutadj.append((m, x, y, nx, ny, b))
    R["cut_adjacent"] = cutadj
    lance = H1.maps["LANCES_ROOM"]
    hx, hy = P.HIDDEN_MAX_ELIXER["new"][2], P.HIDDEN_MAX_ELIXER["new"][3]
    R["hidden_item_face_cell_new"] = (hx, hy + 1) in set(map(tuple, new.get("LANCES_ROOM", [])))
    R["hidden_item_cell_native_reachable"] = (hx, hy + 1) in c0.get("LANCES_ROOM", set())
    R["ok"] = (not R["traps"] and not R["lost"] and not R["retiled"] and not R["new_edges"] and not R["gate_break"] and not R["unexpected_maps"]
               and not R["strip_problems"] and all(not r["native_grass_or_water_inside"] and r["new_cells_of_kind"] > 0 for r in rects)
               and not uncovered and all(s["dist"] > 2 for s in sight) and R["hidden_item_face_cell_new"] and not R["hidden_item_cell_native_reachable"])
    return R

if __name__ == "__main__":
    repo = sys.argv[1]
    trees = sys.argv[3:] if len(sys.argv) > 3 else []
    R = run(repo, trees)
    json.dump(R, open(sys.argv[2], "w"), indent=1, default=list)
    for k in ("new_cells", "components", "traps", "lost", "retiled", "new_edges", "gate_break", "attachments", "unexpected_maps", "strip_changes", "strip_problems", "new_grass_water_outside_rects", "sight", "walkers", "cut_adjacent", "hidden_item_face_cell_new", "hidden_item_cell_native_reachable", "ok"):
        print(k, R[k])
    for r in R["rects"]:
        print("rect", r)
