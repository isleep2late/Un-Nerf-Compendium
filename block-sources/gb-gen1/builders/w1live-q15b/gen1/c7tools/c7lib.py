"""Shared helpers for the round 7 Gen 1 REMATCH lane (D1-gen1).

Source edits (same-size hooks under IF DEF(UNC_REMATCH)), map-file free space,
address choice, checksum balance, build variants and the layering proof.
"""
import hashlib, json, os, re, shutil, subprocess, sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
WORK = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work"
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/v103/hack-unnerf/tools")
import romio  # noqa: E402  (IPS/BPS make/apply used by round 6)
sys.path.insert(0, WORK + "/oak/rgb-jp/c1caps/out/tools")
import bps  # noqa: E402,F401

LEADER_TEXTS = ["PewterGymBrockText", "CeruleanGymMistyText", "VermilionGymLTSurgeText",
                "CeladonGymErikaText", "FuchsiaGymKogaText", "SaffronGymSabrinaText",
                "CinnabarGymBlaineText", "ViridianGymGiovanniText", "LoreleisRoomLoreleiText",
                "BrunosRoomBrunoText", "AgathasRoomAgathaText", "LancesRoomLanceText",
                "ChampionsRoomRivalText"]


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def rd(p):
    return open(p, "rb").read()


# ---------------------------------------------------------------- source edits
def wrap(path, old, new, after=None, tag="UNC_REMATCH"):
    """Replace the first `old` (after `after`, if given) by an IF/ELSE/ENDC
    block. Idempotent: does nothing when the file already has the new text."""
    s = open(path).read()
    block = "IF DEF(%s)\n%s\nELSE\n%s\nENDC\n" % (tag, new.rstrip("\n"), old.rstrip("\n"))
    if block in s:
        return False
    start = s.index(after) if after else 0
    i = s.index(old, start)
    s = s[:i] + block + s[i + len(old):]
    open(path, "w").write(s)
    return True


def swap_textptr(path, label, stub, tag="UNC_REMATCH"):
    s = open(path).read()
    m = re.search(r"^(\s*dw_const\s+)%s(\s*,\s*\S+)\s*$" % re.escape(label), s, re.M)
    if not m:
        m = re.search(r"^(\s*dw\s+)%s()\s*$" % re.escape(label), s, re.M)
    assert m, (path, label)
    line = m.group(0)
    newline = line.replace(label, stub, 1)
    block = "IF DEF(%s)\n%s\nELSE\n%s\nENDC" % (tag, newline, line)
    if block in s:
        return False
    s = s.replace(line, block, 1)
    open(path, "w").write(s)
    return True


def export_label(path, label):
    """label: -> label:: (symbol visibility only; no byte changes)"""
    s = open(path).read()
    if re.search(r"^%s::" % re.escape(label), s, re.M):
        return False
    s2, n = re.subn(r"^%s:(?!:)" % re.escape(label), label + "::", s, count=1, flags=re.M)
    assert n == 1, (path, label)
    open(path, "w").write(s2)
    return True


def append_once(path, text):
    s = open(path).read()
    if text.strip() in s:
        return False
    open(path, "a").write(("" if s.endswith("\n") else "\n") + text)
    return True


# ---------------------------------------------------------------- map/free space
def parse_map(path, nbanks):
    """Return {bank: [(start, end_inclusive), ...]} of EMPTY ROM ranges.
    Banks the map does not list (past the last used bank) are fully free."""
    free = {}
    seen = set()
    bank = None
    for line in open(path, errors="replace"):
        m = re.match(r"^(ROM0|ROMX) bank #(\d+):", line)
        if m:
            bank = int(m.group(2))
            seen.add(bank)
            free.setdefault(bank, [])
            continue
        if re.match(r"^(WRAM|SRAM|VRAM|HRAM|OAM|WRAMX)", line):
            bank = None
            continue
        m = re.match(r"^\s*EMPTY: \$([0-9a-f]+)-\$([0-9a-f]+)", line, re.I)
        if m and bank is not None:
            a, b = int(m.group(1), 16), int(m.group(2), 16)
            if b < 0x8000:
                free[bank].append((a, b))
    for b in range(1, nbanks):
        if b not in seen:
            free[b] = [(0x4000, 0x7FFF)]
    return free


def intersect(fa, fb):
    out = {}
    for b in fa:
        if b not in fb:
            continue
        r = []
        for a1, a2 in fa[b]:
            for b1, b2 in fb[b]:
                lo, hi = max(a1, b1), min(a2, b2)
                if lo <= hi:
                    r.append((lo, hi))
        out[b] = r
    return out


def take_top(free, bank, size, align=0x10):
    best = None
    for a, b in free.get(bank, []):
        if b - a + 1 >= size + 0x20:
            start = (b + 1 - size) & ~(align - 1)
            if start >= a and (best is None or start > best):
                best = start
    assert best is not None, ("no room", bank, size)
    _reserve(free, bank, best, best + size - 1)
    return best


def take_bank(free, size, avoid, align=0x100):
    """Largest free range in a bank not in `avoid`; returns (bank, addr)."""
    cands = []
    for bk, rs in free.items():
        if bk == 0 or bk in avoid:
            continue
        for a, b in rs:
            s = (a + align - 1) & ~(align - 1)
            if b - s + 1 >= size:
                cands.append((b - s + 1, -bk, bk, s))
    assert cands, ("no bank with", size)
    cands.sort(reverse=True)
    _, _, bk, s = cands[0]
    _reserve(free, bk, s, s + size - 1)
    return bk, s


def _reserve(free, bank, lo, hi):
    r = []
    for a, b in free[bank]:
        if b < lo or a > hi:
            r.append((a, b))
        else:
            if a < lo:
                r.append((a, lo - 1))
            if b > hi:
                r.append((hi + 1, b))
    free[bank] = r


def load_sym(p):
    d = {}
    for line in open(p, errors="replace"):
        t = line.split()
        if len(t) >= 2 and ":" in t[0] and not line.startswith(";"):
            try:
                b, a = t[0].split(":")
                d[t[1]] = (int(b, 16), int(a, 16))
            except ValueError:
                pass
    return d


def off(b, a):
    return a if a < 0x4000 else b * 0x4000 + a - 0x4000


# ---------------------------------------------------------------- checksum balance
def gsum(rom):
    return (sum(rom) - rom[0x14E] - rom[0x14F]) & 0xFFFF


def balance_bytes(delta, pad):
    """bytes that cancel `delta` (= sum(block on) - sum(block off), mod 65536)
    when written over `pad` filler: pad 0x00 can only add, pad 0xFF only take."""
    if pad == 0x00:
        need = (-delta) & 0xFFFF
        out = []
        while need:
            v = min(255, need)
            out.append(v)
            need -= v
        return out
    need = delta & 0xFFFF
    out = []
    while need:
        v = min(255, need)
        out.append(0xFF - v)
        need -= v
    return out


def inc_lines(vals):
    lines = []
    for i in range(0, len(vals), 16):
        lines.append("\tdb " + ", ".join("$%02x" % v for v in vals[i:i + 16]))
    return lines


# ---------------------------------------------------------------- patches and proofs
def ips(a, b):
    return romio.ips_make(a, b)


def ips_apply(a, p):
    return bytes(romio.ips_apply(a, p))


def bps_make(a, b):
    return romio.bps_make(a, b)


def bps_apply(a, p):
    r = bps.apply(a, p)
    return bytes(r[0] if isinstance(r, tuple) else r)


def changed(a, b):
    return {i for i in range(min(len(a), len(b))) if a[i] != b[i]}


def run(cmd, cwd, log):
    with open(log, "a") as f:
        f.write("$ (cd %s && %s)\n" % (cwd, cmd))
        f.flush()
        r = subprocess.run(cmd, shell=True, cwd=cwd, stdout=f, stderr=subprocess.STDOUT)
    if r.returncode:
        raise SystemExit("command failed rc %d: %s (see %s)" % (r.returncode, cmd, log))


def set_switch(path, name, on):
    s = open(path).read()
    pat = re.compile(r"^;?\s*DEF %s EQU 1" % name, re.M)
    assert pat.search(s), (path, name)
    s = pat.sub(("DEF %s EQU 1" if on else ";DEF %s EQU 1") % name, s)
    open(path, "w").write(s)
