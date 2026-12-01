import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import discover as D

def report(paths):
    roms = [open(p, "rb").read() for p in paths]
    frees = [D.free_space(r) for r in roms]
    R = {}
    for name, bank, rx in D.FREE:
        row = {"bank": bank, "roms": []}
        for rom, fr in zip(roms, frees):
            f = fr[name]
            o, n = f["offset"], f["size"]
            row["roms"].append({"offset": o, "address": f["address"], "size": n, "before": rom[o - 12:o].hex(), "bytes": rom[o:o + n].hex()})
        if len(roms) == 2:
            a0, a1 = row["roms"]
            t = min(a0["size"], a1["size"])
            x = bytes.fromhex(a0["bytes"])[-t:]
            y = bytes.fromhex(a1["bytes"])[-t:]
            b0, b1 = bytes.fromhex(a0["before"]), bytes.fromhex(a1["before"])
            row["compared_tail"] = t
            row["tail_bytes_equal"] = sum(1 for p, q in zip(x, y) if p == q)
            row["before_bytes_equal"] = sum(1 for p, q in zip(b0, b1) if p == q)
        R[name] = row
    return R

if __name__ == "__main__":
    R = report(sys.argv[1:3])
    for name, row in R.items():
        print("%-6s bank %02x" % (name, row["bank"]), "last", row.get("compared_tail"), "bytes of the bank: equal in both ROMs", row.get("tail_bytes_equal"), "; of the 12 bytes before the region equal:", row.get("before_bytes_equal"))
        for r in row["roms"]:
            print("   offset %05x size %3d before %s" % (r["offset"], r["size"], r["before"]))
            print("     ", r["bytes"])
    if len(sys.argv) > 3:
        json.dump(R, open(sys.argv[3], "w"), indent=1)
