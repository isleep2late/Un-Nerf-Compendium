"""Lane R1 host check (UNTESTED DRAFT): TRE Johto LEVEL255 table and stacking with the hack's other add-ons."""
import glob, json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hacklist, tre255
from sigs import caps
romio = caps.romio
PG = os.path.dirname(os.path.dirname(HERE))
h = hacklist.BYKEY["tre-johto"]
plain = open(h["plain"], "rb").read()
D = os.path.join(os.path.dirname(HERE), "out", "hacks", "tre-johto", "addons")
lv = open(glob.glob(os.path.join(D, "*.LEVEL255.ips"))[0], "rb").read()
rom = romio.ips_apply(plain, lv)
fails = []
T = tre255.find_table(plain)
old = struct.unpack_from("<%dI" % (151 * 8), plain, T)
ptrs = [o for o in range(0, len(plain) - 3, 4) if struct.unpack_from("<I", plain, o)[0] == 0x08000000 + T]
new = {struct.unpack_from("<I", rom, p)[0] for p in ptrs}
if len(new) != 1:
    fails.append("pointers disagree %s" % new)
N = new.pop() - 0x08000000
rows = [struct.unpack_from("<256I", rom, N + 1024 * g) for g in range(8)]
for g in range(8):
    if list(rows[g][:151]) != list(old[151 * g:151 * g + 151]):
        fails.append("curve %d levels 0-150 differ from the hack's" % g)
    if any(rows[g][n] <= rows[g][n - 1] for n in range(151, 256)):
        fails.append("curve %d not rising past 150" % g)
print("levels 151 / 200 / 255 per curve:", [(rows[g][151], rows[g][200], rows[g][255]) for g in range(8)])
for k in range(0, 0x5A0000, 2):
    if tre255._pair(rom, k, 151, 2) is not None and any(abs(k - u) < 0x60 for p in ptrs for u in tre255.ldr_users(rom, p)):
        fails.append("stride 604 left at 0x%X" % k)
mine = [(o, o + len(b)) for o, b, _ in romio.ips_decode(lv)]
for f in sorted(glob.glob(os.path.join(PG, "gen3-hacks-live-q13", "em", "out", "hacks", "tre-johto", "addons", "*.ips"))):
    rr = [(o, o + len(b)) for o, b, _ in romio.ips_decode(open(f, "rb").read())]
    hit = [(a, b) for a, b in mine for c, d in rr if a < d and c < b]
    print("%-70s overlap with LEVEL255: %s" % (os.path.basename(f), [hex(a) for a, _ in hit[:4]] or "none"))
    if hit:
        fails.append("overlap with %s" % os.path.basename(f))
print("TRE255 CHECK %s %s" % ("PASS" if not fails else "FAIL", fails))
