#!/usr/bin/env python3
import argparse, hashlib, os, struct, zlib

MU = 0x200
TITLES = {
    0x000400000011C400: "Pokemon Omega Ruby",
    0x000400000011C500: "Pokemon Alpha Sapphire",
    0x00040000001B5000: "Pokemon Ultra Sun",
    0x00040000001B5100: "Pokemon Ultra Moon",
}
CHUNK = 64 << 20
UPDATES = {
    0x0000000000055D00: ("1.5", "v1.5/all"),
    0x0000000000055E00: ("1.5", "v1.5/all"),
    0x000000000011C400: ("1.4", None),
    0x000000000011C500: ("1.4", None),
    0x0000000000164800: ("1.2", "v1.2/all"),
    0x0000000000175E00: ("1.2", "v1.2/all"),
    0x00000000001B5000: ("1.2", "update-1.2"),
    0x00000000001B5100: ("1.2", "update-1.2"),
}
def update_warning(tid):
    ver, folder = UPDATES.get(tid & 0xFFFFFFFF, ("", None))
    if not ver:
        return
    print()
    print("[WARNING] Do not install the %s update for this game on top of this file." % ver)
    print("  The update replaces the game code, so the patched code (level 255, EV total and the rest) is not used.")
    print("  A Pokemon above level 100 then shows a negative Exp. to next level and drops back to 100 after a battle.")
    if folder:
        print("  Remove the update, or keep it and run this tool on the update file too: it writes a mods folder")
        print("  to copy into Azahar's load/mods/%016X/ or luma/titles/%016X/ (do not copy azahar-mods/%016X/%s by hand:" % ((0x0004000000000000 | (tid & 0xFFFFFFFF),) * 3 + (folder,)))
        print("  Azahar and Luma skip its exheader patch, and the level 255 code then breaks).")
    else:
        print("  Remove the update: this folder has no patch set for the %s update." % ver)


def u32(b, o): return struct.unpack_from("<I", b, o)[0]
def u64(b, o): return struct.unpack_from("<Q", b, o)[0]
def align(x, a): return (x + a - 1) & ~(a - 1)
def crc(b): return zlib.crc32(b) & 0xFFFFFFFF


class PatchError(Exception):
    pass


def bps_apply(patch, source):
    if patch[:4] != b"BPS1":
        raise PatchError("not a BPS patch")
    if crc(patch[:-4]) != u32(patch, len(patch) - 4):
        raise PatchError("BPS patch file is damaged (patch CRC32 mismatch)")
    pos = 4

    def num():
        nonlocal pos
        data, shift = 0, 1
        while True:
            x = patch[pos]; pos += 1
            data += (x & 0x7F) * shift
            if x & 0x80:
                return data
            shift <<= 7
            data += shift

    ssize, tsize, msize = num(), num(), num()
    pos += msize
    src_crc, tgt_crc = u32(patch, len(patch) - 12), u32(patch, len(patch) - 8)
    if len(source) != ssize or crc(source) != src_crc:
        raise PatchError("this file is not the one the patch was made for (size %d CRC32 %08X, expected size %d CRC32 %08X)"
                         % (len(source), crc(source), ssize, src_crc))
    out = bytearray(tsize)
    op = sro = tro = 0
    end = len(patch) - 12
    while pos < end:
        d = num(); cmd = d & 3; ln = (d >> 2) + 1
        if cmd == 0:
            out[op:op + ln] = source[op:op + ln]; op += ln
        elif cmd == 1:
            out[op:op + ln] = patch[pos:pos + ln]; pos += ln; op += ln
        elif cmd == 2:
            d = num(); sro += -(d >> 1) if d & 1 else (d >> 1)
            out[op:op + ln] = source[sro:sro + ln]; sro += ln; op += ln
        else:
            d = num(); tro += -(d >> 1) if d & 1 else (d >> 1)
            for _ in range(ln):
                out[op] = out[tro]; op += 1; tro += 1
    if op != tsize or crc(out) != tgt_crc:
        raise PatchError("BPS result failed its CRC32 check")
    return bytes(out)


def ips_apply(patch, source, grow=False):
    if patch[:5] != b"PATCH":
        raise PatchError("not an IPS patch")
    out = bytearray(source); i = 5
    while patch[i:i + 3] != b"EOF":
        off = int.from_bytes(patch[i:i + 3], "big"); sz = int.from_bytes(patch[i + 3:i + 5], "big"); i += 5
        if sz == 0:
            rl = int.from_bytes(patch[i:i + 2], "big"); data = bytes([patch[i + 2]]) * rl; i += 3
        else:
            data = patch[i:i + sz]; i += sz
        if off + len(data) > len(out) and grow:
            out.extend(bytes(off + len(data) - len(out)))
        if off + len(data) > len(out):
            raise PatchError("IPS record writes past the end of the file")
        out[off:off + len(data)] = data
    return bytes(out)


def apply_patch(path, source, resize=False):
    data = open(path, "rb").read()
    out = bps_apply(data, source) if path.endswith(".bps") else ips_apply(data, source, resize)
    if len(out) != len(source) and not resize:
        raise PatchError("%s changes the file size; only same-size patches are supported" % path)
    return out


def blz_decompress(data):
    top = u32(data, len(data) - 8); extra = u32(data, len(data) - 4)
    out = bytearray(len(data) + extra); out[:len(data)] = data
    i = len(data) - (top >> 24); stop = len(data) - (top & 0xFFFFFF); o = len(out)
    while i > stop:
        i -= 1; flags = data[i]
        for _ in range(8):
            if i <= stop:
                break
            if flags & 0x80:
                i -= 2; v = data[i] | (data[i + 1] << 8)
                ln = (v >> 12) + 3; disp = (v & 0xFFF) + 3
                for _ in range(ln):
                    o -= 1; out[o] = out[o + disp]
            else:
                i -= 1; o -= 1; out[o] = data[i]
            flags = (flags << 1) & 0xFF
    return bytes(out)


def pick(base, stem):
    for ext in (".bps", ".ips"):
        if os.path.isfile(base + stem + ext):
            return base + stem + ext
    return None


def load_patch_set(mods_dir):
    code = pick(os.path.join(mods_dir, "exefs", ""), "code")
    romfs = {}
    root = os.path.join(mods_dir, "romfs_ext")
    for dp, _dn, files in os.walk(root):
        for fn in sorted(files):
            if not fn.endswith((".bps", ".ips")):
                continue
            rel = os.path.relpath(os.path.join(dp, fn[:-4]), root).replace(os.sep, "/")
            if rel not in romfs or fn.endswith(".bps"):
                romfs[rel] = os.path.join(dp, fn)
    return code, romfs


class Container:
    def __init__(self, f):
        self.f = f
        f.seek(0); h = f.read(0x4000)
        if h[0x100:0x104] == b"NCSD":
            self.kind = "3ds"; self.ncsd = bytearray(h[:0x4000])
            self.ncch = u32(h, 0x120) * MU
        else:
            hs, _t, _v, cert, tik, tmd, meta = struct.unpack_from("<IHHIIII", h, 0)
            if hs != 0x2020:
                raise SystemExit("not a .3ds (NCSD) or .cia file")
            self.kind = "cia"; self.cia_hdr = bytearray(h[:0x2020])
            self.cert_off = align(hs, 64); self.tik_off = align(self.cert_off + cert, 64)
            self.tmd_off = align(self.tik_off + tik, 64); self.tmd_size = tmd
            self.content_off = align(self.tmd_off + tmd, 64)
            self.meta_size = meta
            self.content_size = u64(h, 0x18)
            self.ncch = self.content_off
        f.seek(self.ncch); self.h = bytearray(f.read(0x200))
        if self.h[0x100:0x104] != b"NCCH":
            raise SystemExit("NCCH not found: the file must be decrypted")
        if self.h[0x18F] & 4 == 0:
            raise SystemExit("this file is encrypted; decrypt it first (emulators and this tool need decrypted content)")
        self.tid = u64(self.h, 0x108)
        f.seek(self.ncch + 0x200); self.exh = bytearray(f.read(0x800))
        self.compressed = bool(self.exh[0xD] & 1)
        self.exefs_rel = u32(self.h, 0x1A0) * MU
        self.exefs_size = u32(self.h, 0x1A4) * MU
        self.romfs_rel = u32(self.h, 0x1B0) * MU
        self.romfs_size = u32(self.h, 0x1B4) * MU
        self.content_len = u32(self.h, 0x104) * MU
        f.seek(self.ncch + self.exefs_rel); self.exefs_hdr = bytearray(f.read(0x200))

    def exefs_entries(self):
        out = []
        for i in range(10):
            e = self.exefs_hdr[i * 16:(i + 1) * 16]
            name = e[:8].rstrip(b"\0").decode("ascii")
            if name:
                out.append((i, name, u32(e, 8), u32(e, 12)))
        return out

    def read_exefs(self, name, ncch_base=None):
        base = self.ncch if ncch_base is None else ncch_base
        for _i, n, off, size in self.exefs_entries():
            if n == name:
                self.f.seek(base + self.exefs_rel + 0x200 + off); return self.f.read(size)
        raise SystemExit("ExeFS has no %s" % name)


class RomFS:
    def __init__(self, f, base):
        self.f = f; self.base = base
        f.seek(base); iv = f.read(0x60)
        if iv[:4] != b"IVFC":
            raise SystemExit("RomFS IVFC header not found")
        self.master_size = u32(iv, 8)
        lv = [(u64(iv, 0x0C + 0x18 * k + 8), 1 << u32(iv, 0x0C + 0x18 * k + 16)) for k in range(3)]
        (self.l1_size, self.b1), (self.l2_size, self.b2), (self.l3_size, self.b3) = lv
        self.l3 = base + align(0x60 + self.master_size, self.b3)
        self.l1 = self.l3 + align(self.l3_size, self.b3)
        self.l2 = self.l1 + align(self.l1_size, self.b1)
        f.seek(self.l3); hh = struct.unpack("<10I", f.read(0x28))
        self.dmo, self.dml, self.fmo, self.fml, self.fdo = hh[3], hh[4], hh[7], hh[8], hh[9]

    def files(self):
        f = self.f
        f.seek(self.l3 + self.dmo); dm = f.read(self.dml)
        f.seek(self.l3 + self.fmo); fm = f.read(self.fml)
        out = {}

        def walk(doff, prefix):
            fo = u32(dm, doff + 0xC)
            while fo != 0xFFFFFFFF:
                n = u32(fm, fo + 0x1C)
                out[prefix + fm[fo + 0x20:fo + 0x20 + n].decode("utf-16le")] = (self.fdo + u64(fm, fo + 8), u64(fm, fo + 0x10))
                fo = u32(fm, fo + 4)
            co = u32(dm, doff + 8)
            while co != 0xFFFFFFFF:
                n = u32(dm, co + 0x14)
                walk(co, prefix + dm[co + 0x18:co + 0x18 + n].decode("utf-16le") + "/")
                co = u32(dm, co + 4)

        walk(0, "")
        return out

    def _block(self, start, size, bs, idx):
        self.f.seek(start + idx * bs); b = self.f.read(bs)
        valid = max(0, min(bs, size - idx * bs))
        return b[:valid] + b"\0" * (bs - valid)

    def _check_or_set(self, table_start, idx, digest, write):
        self.f.seek(table_start + idx * 32)
        if write:
            self.f.write(digest); return True
        return self.f.read(32) == digest

    def refresh(self, l3_ranges, write):
        b3 = sorted({k for s, e in l3_ranges for k in range(s // self.b3, (e - 1) // self.b3 + 1)})
        ok = True
        for k in b3:
            ok &= self._check_or_set(self.l2, k, hashlib.sha256(self._block(self.l3, self.l3_size, self.b3, k)).digest(), write)
        b2 = sorted({k * 32 // self.b2 for k in b3})
        for k in b2:
            ok &= self._check_or_set(self.l1, k, hashlib.sha256(self._block(self.l2, self.l2_size, self.b2, k)).digest(), write)
        b1 = sorted({k * 32 // self.b1 for k in b2})
        for k in b1:
            ok &= self._check_or_set(self.base + 0x60, k, hashlib.sha256(self._block(self.l1, self.l1_size, self.b1, k)).digest(), write)
        return ok


def copy_range(src, dst, src_off, length, dst_off=None):
    src.seek(src_off)
    if dst_off is not None:
        dst.seek(dst_off)
    while length:
        n = min(CHUNK, length); b = src.read(n)
        if len(b) != n:
            raise SystemExit("input file is truncated")
        dst.write(b); length -= n


def fill(dst, length, byte):
    blk = bytes([byte]) * min(CHUNK, length)
    while length:
        n = min(len(blk), length); dst.write(blk[:n]); length -= n


def romfs_entries(rf):
    f = rf.f
    f.seek(rf.l3 + rf.dmo); dm = f.read(rf.dml)
    f.seek(rf.l3 + rf.fmo); fm = f.read(rf.fml)
    out = []

    def walk(doff):
        fo = u32(dm, doff + 0xC)
        while fo != 0xFFFFFFFF:
            out.append((fo, u64(fm, fo + 8), u64(fm, fo + 0x10)))
            fo = u32(fm, fo + 4)
        co = u32(dm, doff + 8)
        while co != 0xFFFFFFFF:
            walk(co); co = u32(dm, co + 4)

    walk(0)
    return fm, out


def hash_level(f, start, size, bs, dst_start):
    n = (size + bs - 1) // bs
    for k in range(n):
        f.seek(start + k * bs); b = f.read(min(bs, size - k * bs))
        d = hashlib.sha256(b + b"\0" * (bs - len(b))).digest()
        f.seek(dst_start + k * 32); f.write(d)
    return n * 32


def build_romfs(rf, new_by_off, out):
    src = rf.f
    fm, ents = romfs_entries(rf)
    fm = bytearray(fm)
    src.seek(rf.base); iv = bytearray(src.read(0x60))
    l3_hdr_len = rf.fdo
    src.seek(rf.l3); meta = bytearray(src.read(l3_hdr_len))
    layout = []; pos = 0
    for fo, off, size in sorted(ents, key=lambda e: e[1]):
        nsize = len(new_by_off[(rf.fdo + off, size)]) if (rf.fdo + off, size) in new_by_off else size
        pos = align(pos, 16)
        layout.append((fo, off, size, pos, nsize)); struct.pack_into("<QQ", fm, fo + 8, pos, nsize); pos += nsize
    meta[rf.fmo:rf.fmo + rf.fml] = fm
    l3_size = l3_hdr_len + pos
    l2_size = (l3_size + rf.b3 - 1) // rf.b3 * 32
    l1_size = (l2_size + rf.b2 - 1) // rf.b2 * 32
    master = (l1_size + rf.b1 - 1) // rf.b1 * 32
    l3 = align(0x60 + master, rf.b3)
    l1 = l3 + align(l3_size, rf.b3)
    l2 = l1 + align(l1_size, rf.b1)
    total = l2 + l2_size
    struct.pack_into("<I", iv, 8, master)
    lo2 = align(l1_size, rf.b2); lo3 = align(lo2 + l2_size, rf.b3)
    for k, (lo, sz) in enumerate(((0, l1_size), (lo2, l2_size), (lo3, l3_size))):
        struct.pack_into("<QQ", iv, 0x0C + 0x18 * k, lo, sz)
    out.truncate(total)
    out.seek(l3); out.write(meta)
    for fo, off, size, npos, nsize in layout:
        out.seek(l3 + l3_hdr_len + npos)
        key = (rf.fdo + off, size)
        if key in new_by_off:
            out.write(new_by_off[key])
        else:
            copy_range(src, out, rf.l3 + key[0], size)
    hash_level(out, l3, l3_size, rf.b3, l2)
    hash_level(out, l2, l2_size, rf.b2, l1)
    hash_level(out, l1, l1_size, rf.b1, 0x60)
    out.seek(0); out.write(iv)
    out.flush()
    return total, align(0x60 + master, MU) // MU


def build_exefs(c, code):
    files = []
    for i, name, off, size in c.exefs_entries():
        files.append((i, name, code if name == ".code" else c.read_exefs(name)))
    hdr = bytearray(0x200); body = bytearray(); pos = 0
    for i, name, data in files:
        struct.pack_into("<8sII", hdr, i * 16, name.encode("ascii"), pos, len(data))
        hdr[0xC0 + (9 - i) * 32:0xC0 + (10 - i) * 32] = hashlib.sha256(data).digest()
        body += data + b"\0" * (align(len(data), MU) - len(data)); pos = len(body)
    return bytes(hdr + body)


def write_ncch(c, src, dst, new_exefs, romfs_rel, romfs=None):
    rsrc, roff, rsize, rhash = romfs or (src, c.ncch + c.romfs_rel, c.romfs_size, None)
    h = bytearray(c.h); exh = bytearray(c.exh)
    exefs_rel = c.exefs_rel
    exh[0xD] &= 0xFE
    struct.pack_into("<I", h, 0x1A4, len(new_exefs) // MU)
    struct.pack_into("<I", h, 0x1B0, romfs_rel // MU)
    struct.pack_into("<I", h, 0x104, (romfs_rel + rsize) // MU)
    struct.pack_into("<I", h, 0x1B4, rsize // MU)
    if rhash is not None:
        struct.pack_into("<I", h, 0x1B8, rhash)
    h[0x160:0x180] = hashlib.sha256(exh[:0x400]).digest()
    h[0x1C0:0x1E0] = hashlib.sha256(new_exefs[:u32(h, 0x1A8) * MU]).digest()
    dst.seek(c.ncch); dst.write(h); dst.write(exh)
    copy_range(src, dst, c.ncch + 0xA00, exefs_rel - 0xA00)
    dst.write(new_exefs)
    fill(dst, romfs_rel - exefs_rel - len(new_exefs), 0)
    copy_range(rsrc, dst, roff, rsize)


def plan_3ds(c, exefs_len, romfs_size=None):
    romfs_size = c.romfs_size if romfs_size is None else romfs_size
    hdr = bytearray(c.ncsd)
    total = os.fstat(c.f.fileno()).st_size
    card = u32(hdr, 0x104) * MU
    parts = [(u32(hdr, 0x120 + 8 * i), u32(hdr, 0x124 + 8 * i)) for i in range(8)]
    romfs_rel = align(c.exefs_rel + exefs_len, 0x1000)
    p0_new = align(romfs_rel + romfs_size, MU) // MU
    delta = p0_new - parts[0][1]
    old_p0_end = parts[0][0] + parts[0][1]
    old_end = max(o + s for o, s in parts if s)
    if old_end * MU > total:
        raise SystemExit("the input is shorter than its own partition table says; the dump is damaged")
    struct.pack_into("<II", hdr, 0x120, parts[0][0], p0_new)
    for i in range(1, 8):
        off, size = parts[i]
        if size:
            if off < old_p0_end:
                raise SystemExit("unexpected partition layout; nothing was written")
            struct.pack_into("<II", hdr, 0x120 + 8 * i, off + delta, size)
    end = old_end + delta
    writable = u64(hdr, 0x200)
    if writable != 0xFFFFFFFFFFFFFFFF and writable < (1 << 40) and end > writable:
        raise SystemExit("the rebuilt image would overlap the card's save area; nothing was written")
    if end * MU > card:
        raise SystemExit("the rebuilt image does not fit in the card size the header declares; nothing was written")
    if u32(hdr, 0x300):
        struct.pack_into("<I", hdr, 0x300, end * MU)
    out_len = total if total >= card else end * MU
    return dict(hdr=hdr, romfs_rel=romfs_rel, old_p0_end=old_p0_end, old_end=old_end, delta=delta, end=end, out_len=out_len, trimmed=total < card)


def relayout_3ds(c, src, dst, new_exefs, plan, romfs=None):
    copy_range(src, dst, 0, c.ncch, 0)
    write_ncch(c, src, dst, new_exefs, plan["romfs_rel"], romfs)
    dst.seek((plan["old_p0_end"] + plan["delta"]) * MU)
    copy_range(src, dst, plan["old_p0_end"] * MU, (plan["old_end"] - plan["old_p0_end"]) * MU)
    fill(dst, plan["out_len"] - plan["end"] * MU, 0xFF)
    dst.seek(0); dst.write(plan["hdr"])
    return c.ncch, plan["romfs_rel"]


def tmd_fix(c, dst):
    dst.seek(c.tmd_off); tmd = bytearray(dst.read(c.tmd_size))
    sig = struct.unpack_from(">I", tmd, 0)[0]
    sizes = {0x10000: 0x200, 0x10001: 0x100, 0x10002: 0x3C, 0x10003: 0x200, 0x10004: 0x100, 0x10005: 0x3C}
    if sig not in sizes:
        raise SystemExit("unrecognised TMD signature type")
    hdr = align(4 + sizes[sig], 64)
    count = struct.unpack_from(">H", tmd, hdr + 0x9E)[0]
    info = hdr + 0xC4; chunks = info + 64 * 36
    dst.seek(c.content_off)
    h = hashlib.sha256(); left = struct.unpack_from(">Q", tmd, chunks + 8)[0]
    while left:
        b = dst.read(min(CHUNK, left)); h.update(b); left -= len(b)
    tmd[chunks + 16:chunks + 48] = h.digest()
    tmd[info + 4:info + 36] = hashlib.sha256(tmd[chunks:chunks + 48 * count]).digest()
    tmd[hdr + 0xA4:hdr + 0xC4] = hashlib.sha256(tmd[info:info + 64 * 36]).digest()
    dst.seek(c.tmd_off); dst.write(tmd)


def write_mods(out, mods, code_patch, new_exh, edits, rf, table):
    if os.path.exists(out) and os.listdir(out):
        raise SystemExit("%s is not empty; give an empty or new folder. Nothing was written." % out)
    by_off = {o: n for o, _x, n in edits}
    names = {off: path for path, (off, _s) in table.items()}
    os.makedirs(out, exist_ok=True)
    if new_exh is not None:
        with open(os.path.join(out, "exheader.bin"), "wb") as f:
            f.write(new_exh)
        print("[mods] exheader.bin")
    if code_patch:
        os.makedirs(os.path.join(out, "exefs"), exist_ok=True)
        dst = os.path.join(out, "exefs", os.path.basename(code_patch))
        with open(code_patch, "rb") as f, open(dst, "wb") as g:
            g.write(f.read())
        print("[mods] exefs/%s" % os.path.basename(code_patch))
    for off, new in sorted(by_off.items()):
        path = names[off]
        dst = os.path.join(out, "romfs", *path.split("/"))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "wb") as f:
            f.write(new)
        print("[mods] romfs/%s" % path)
    print("[done] %s: copy what is inside it to Azahar's load/mods/<title id>/ or to luma/titles/<title id>/ on a 3DS" % out)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="Bake every Un-Nerf Compendium patch for this generation into a copy of a decrypted .3ds or .cia")
    ap.add_argument("game", help="decrypted .3ds or .cia (it is only read)")
    ap.add_argument("--out", help="output file (default: next to the input, named '<input name> [Un-Nerf Complete]')")
    ap.add_argument("--mods", help="patch set directory (default: azahar-mods/<title id>/all next to this script)")
    ap.add_argument("--verify", action="store_true", help="check that every patch applies, write nothing")
    ap.add_argument("--mods-out", help="write a ready mods folder (exheader.bin, exefs code patch, full patched RomFS files under romfs/) into this folder instead of a new game file; for Azahar load/mods/<title id>/ or Luma luma/titles/<title id>/")
    a = ap.parse_args()
    src = open(a.game, "rb")
    c = Container(src)
    base_tid = c.tid & ~0xE00000000
    update = base_tid != c.tid
    title = TITLES.get(base_tid)
    if title is None:
        raise SystemExit("title %016X is not one this tool knows" % c.tid)
    if update:
        sets = sorted(d for d in os.listdir(os.path.join(here, "azahar-mods", "%016X" % base_tid)) if d.startswith("update-")) if os.path.isdir(os.path.join(here, "azahar-mods", "%016X" % base_tid)) else []
        if not a.mods and not sets:
            raise SystemExit("%s: this is an update, and there is no update patch set for it" % title)
        mods = a.mods or os.path.join(here, "azahar-mods", "%016X" % base_tid, sets[-1])
        title += " update"
    else:
        mods = a.mods or os.path.join(here, "azahar-mods", "%016X" % c.tid, "all")
    if not os.path.isdir(mods):
        raise SystemExit("no patch set for %s at %s; run the copy of this tool that sits in that game's folder" % (title, mods))
    code_patch, romfs_patches = load_patch_set(mods)
    if not code_patch and not romfs_patches:
        raise SystemExit("no patches found in %s" % mods)
    print("[info] %s (%016X), %s, .code %s" % (title, c.tid, c.kind, "compressed" if c.compressed else "flat"))
    raw_code = c.read_exefs(".code")
    code = blz_decompress(raw_code) if c.compressed else raw_code
    new_code = code
    exh_path = os.path.join(mods, "exheader.bin")
    new_exh = open(exh_path, "rb").read() if os.path.isfile(exh_path) else None
    if new_exh is None and os.path.isfile(exh_path + ".bps"):
        exh_path += ".bps"
        try:
            new_exh = bps_apply(open(exh_path, "rb").read(), bytes(c.exh))
        except PatchError as e:
            raise SystemExit("[abort] exheader: %s. Nothing was written." % e)
    if new_exh is not None:
        if len(new_exh) != 0x800:
            raise SystemExit("exheader.bin is %d bytes, expected 2048. Nothing was written." % len(new_exh))
        if new_exh[:0x10] != bytes(c.exh[:0x10]):
            raise SystemExit("exheader.bin is not this title's exheader. Nothing was written.")
        print("[exheader] %s: %08X -> %08X" % (os.path.relpath(exh_path, mods), crc(bytes(c.exh)), crc(new_exh)))
    try:
        if code_patch:
            new_code = apply_patch(code_patch, code, new_exh is not None)
            print("[code] %s: .code %08X -> %08X" % (os.path.relpath(code_patch, mods), crc(code), crc(new_code)))
        rf = RomFS(src, c.ncch + c.romfs_rel)
        table = rf.files()
        edits = []
        skipped = []
        for path in sorted(romfs_patches):
            if path not in table:
                if update:
                    skipped.append(path)
                    continue
                raise SystemExit("RomFS has no %s" % path)
            off, size = table[path]
            src.seek(rf.l3 + off); old = src.read(size)
            new = apply_patch(romfs_patches[path], old, True)
            print("[romfs] %s: %s %08X -> %08X" % (os.path.relpath(romfs_patches[path], mods), path, crc(old), crc(new)))
            edits.append((off, old, new))
        if not rf.refresh([(o, o + len(x)) for o, x, _n in edits], False):
            raise SystemExit("the RomFS hash tree of the input does not verify; refusing to patch a damaged dump")
    except PatchError as e:
        raise SystemExit("[abort] %s. Nothing was written." % e)
    if skipped:
        print("[romfs] %d patched files are not in the update; the game reads them from the base game, so patch the base game with this tool too" % len(skipped))
    if update and not a.mods_out:
        a.mods_out = os.path.join(os.path.dirname(os.path.abspath(a.game)), "%s [Un-Nerf mods %016X]" % (os.path.splitext(os.path.basename(a.game))[0], base_tid))
    if a.mods_out:
        if a.verify:
            print("[verify] every patch applies; nothing written"); return
        write_mods(a.mods_out, mods, code_patch, new_exh, edits, rf, table)
        return
    plan = None
    grow = any(len(n) != len(x) for _o, x, n in edits)
    relayout = c.compressed or len(new_code) != len(code) or (new_exh is not None and new_exh != bytes(c.exh))
    if new_exh is not None:
        c.exh = bytearray(new_exh)
    if grow:
        if c.kind != "3ds":
            raise SystemExit("a RomFS file grows; a .cia cannot be relaid out by this tool, use the .3ds dump. Nothing was written.")
        new_exefs = build_exefs(c, new_code)
        print("[plan] RomFS rebuilt: %d file(s) change size" % sum(1 for _o, x, n in edits if len(n) != len(x)))
    elif relayout:
        if c.kind != "3ds":
            raise SystemExit("a .cia whose .code is compressed or whose .code or exheader changes is not supported; use the .3ds dump. Nothing was written.")
        new_exefs = build_exefs(c, new_code)
        plan = plan_3ds(c, len(new_exefs))
        print("[plan] .code stored uncompressed: RomFS and later partitions move by 0x%X bytes%s"
              % (plan["delta"] * MU, ", trimmed output" if plan["trimmed"] else ""))
    if a.verify:
        print("[verify] every patch applies; nothing written"); return
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(a.game)),
                                "%s [Un-Nerf Complete]%s" % os.path.splitext(os.path.basename(a.game)))
    if os.path.realpath(out) == os.path.realpath(a.game) or (os.path.exists(out) and os.path.samefile(out, a.game)):
        raise SystemExit("the output must be a different file from the input")
    tmp = out + ".part"
    try:
        with open(tmp, "w+b") as dst:
            print("[copy] %s -> %s%s" % (os.path.basename(a.game), out, " (RomFS rebuilt)" if grow else " (rebuilt with the .code stored uncompressed)" if plan else ""))
            if grow:
                with open(out + ".romfs", "w+b") as rtmp:
                    rsize, rhash = build_romfs(rf, {(o, len(x)): n for o, x, n in edits}, rtmp)
                    plan = plan_3ds(c, len(new_exefs), align(rsize, MU))
                    ncch_out, romfs_rel = relayout_3ds(c, src, dst, new_exefs, plan, (rtmp, 0, rsize, rhash))
                os.remove(out + ".romfs")
                edits = []
            elif plan:
                ncch_out, romfs_rel = relayout_3ds(c, src, dst, new_exefs, plan)
            else:
                copy_range(src, dst, 0, os.fstat(src.fileno()).st_size, 0)
                ncch_out, romfs_rel = c.ncch, c.romfs_rel
                if new_code != code:
                    for i, name, off, size in c.exefs_entries():
                        if name == ".code":
                            dst.seek(ncch_out + c.exefs_rel + 0x200 + off); dst.write(new_code)
                            hd = bytearray(c.exefs_hdr)
                            hd[0xC0 + (9 - i) * 32:0xC0 + (10 - i) * 32] = hashlib.sha256(new_code).digest()
                            dst.seek(ncch_out + c.exefs_rel); dst.write(hd)
                            nh = bytearray(c.h)
                            dst.seek(ncch_out + c.exefs_rel); region = dst.read(u32(nh, 0x1A8) * MU)
                            nh[0x1C0:0x1E0] = hashlib.sha256(region).digest()
                            dst.seek(ncch_out); dst.write(nh)
            orf = RomFS(dst, ncch_out + romfs_rel)
            for off, _old, new in edits:
                dst.seek(orf.l3 + off); dst.write(new)
            orf.refresh([(o, o + len(n)) for o, _x, n in edits], True)
            dst.flush()
            if not orf.refresh([(o, o + len(n)) for o, _x, n in edits], False):
                raise SystemExit("internal error: RomFS hash tree did not verify after writing")
            dst.seek(ncch_out); nh = bytearray(dst.read(0x200))
            dst.seek(ncch_out + romfs_rel); region = dst.read(u32(nh, 0x1B8) * MU)
            nh[0x1E0:0x200] = hashlib.sha256(region).digest()
            dst.seek(ncch_out); dst.write(nh)
            if c.kind == "cia":
                tmd_fix(c, dst)
        os.replace(tmp, out)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise
    print("[done] %s" % out)
    update_warning(c.tid)


if __name__ == "__main__":
    main()
