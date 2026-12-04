"""Stackable add-on layers: positional BPS (SourceRead/TargetRead only, target size = source size).

A positional BPS is a normal BPS: applied to the base build it passes every checksum. Because it never moves
bytes, it can also be applied on top of other add-ons; the applier then skips the source/target CRC (the patch
CRC is still checked). apply_addon() below is that applier; is2l/iswitch2late do the same.
"""
import hashlib, struct, zlib

CH = 1 << 16


def diff_runs(a, b):
    """[(offset, bytes)] runs where b differs from a (same length)."""
    if len(a) != len(b):
        raise SystemExit('add-on builds must keep the ROM size (%d vs %d)' % (len(a), len(b)))
    runs = []
    cur_s, cur = None, bytearray()
    mv_a, mv_b = memoryview(a), memoryview(b)
    for c in range(0, len(a), CH):
        if mv_a[c:c + CH] == mv_b[c:c + CH]:
            continue
        end = min(c + CH, len(a))
        for i in range(c, end):
            if a[i] != b[i]:
                if cur_s is not None and i == cur_s + len(cur):
                    cur.append(b[i])
                else:
                    if cur_s is not None:
                        runs.append((cur_s, bytes(cur)))
                    cur_s, cur = i, bytearray([b[i]])
    if cur_s is not None:
        runs.append((cur_s, bytes(cur)))
    return merge_runs(runs, b)


def merge_runs(runs, b, gap=0):
    """Join runs closer than `gap` (the joined bytes are taken from b, so they are the target's own bytes)."""
    out = []
    for s, data in runs:
        if out and s - (out[-1][0] + len(out[-1][1])) <= gap:
            ps = out[-1][0]
            out[-1] = (ps, bytes(b[ps:s + len(data)]))
        else:
            out.append((s, data))
    return out


def offsets(runs):
    o = set()
    for s, data in runs:
        o.update(range(s, s + len(data)))
    return o


def vlq(n):
    out = bytearray()
    while True:
        x = n & 0x7F
        n >>= 7
        if n == 0:
            out.append(0x80 | x)
            return bytes(out)
        out.append(x)
        n -= 1


def bps_positional(base, runs):
    size = len(base)
    p = bytearray(b'BPS1') + vlq(size) + vlq(size) + vlq(0)
    pos = 0
    target = bytearray(base)
    for s, data in runs:
        if s > pos:
            p += vlq(((s - pos - 1) << 2) | 0)      # SourceRead
        p += vlq(((len(data) - 1) << 2) | 1)        # TargetRead
        p += data
        target[s:s + len(data)] = data
        pos = s + len(data)
    if pos < size:
        p += vlq(((size - pos - 1) << 2) | 0)
    p += struct.pack('<II', zlib.crc32(base) & 0xFFFFFFFF, zlib.crc32(target) & 0xFFFFFFFF)
    p += struct.pack('<I', zlib.crc32(p) & 0xFFFFFFFF)
    return bytes(p), bytes(target)


def rvlq(p, i):
    data, shift = 0, 1
    while True:
        x = p[i]
        i += 1
        data += (x & 0x7F) * shift
        if x & 0x80:
            return data, i
        shift <<= 7
        data += shift


def apply_addon(rom, patch, strict=False):
    """Apply a positional BPS in place on bytearray rom. strict=True also checks source/target CRC (base only)."""
    if patch[:4] != b'BPS1' or (zlib.crc32(patch[:-4]) & 0xFFFFFFFF) != struct.unpack('<I', patch[-4:])[0]:
        raise SystemExit('not a valid BPS patch')
    i = 4
    ss, i = rvlq(patch, i)
    ts, i = rvlq(patch, i)
    ms, i = rvlq(patch, i)
    i += ms
    if ss != len(rom) or ts != len(rom):
        raise SystemExit('add-on is for a %d-byte ROM, this one is %d' % (ss, len(rom)))
    src_crc, tgt_crc = struct.unpack('<II', patch[-12:-4])
    if strict and (zlib.crc32(rom) & 0xFFFFFFFF) != src_crc:
        raise SystemExit('source CRC mismatch')
    out = 0
    end = len(patch) - 12
    while i < end:
        d, i = rvlq(patch, i)
        act, ln = d & 3, (d >> 2) + 1
        if act == 0:
            out += ln
        elif act == 1:
            rom[out:out + ln] = patch[i:i + ln]
            i += ln
            out += ln
        else:
            raise SystemExit('add-on uses a copy action; it is not positional')
    if strict and (zlib.crc32(rom) & 0xFFFFFFFF) != tgt_crc:
        raise SystemExit('target CRC mismatch')
    return rom


def sha1(b):
    return hashlib.sha1(b).hexdigest()
