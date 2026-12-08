import hashlib, os, struct, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', 'pcevents4', 'tools')]
from ndsfs import header, u16, u32, blz_compress, blz_decompress, arm9_module_params
import ndspy.fnt, ndspy.narc

ITCM = 0x01FF8000


def sha1(b):
    return hashlib.sha1(bytes(b)).hexdigest()


def bl_target(b, o, base):
    h1, h2 = struct.unpack_from('<HH', b, o)
    if (h1 & 0xF800) != 0xF000 or (h2 & 0xE800) != 0xE800:
        return None
    off = ((h1 & 0x7FF) << 12) | ((h2 & 0x7FF) << 1)
    if off & 0x400000:
        off -= 0x800000
    t = base + o + 4 + off
    if (h2 & 0xF800) == 0xE800:
        t &= ~3
    return t


def bl(src, dst):
    off = dst - (src + 4)
    if not -0x400000 <= off < 0x400000 or off & 1:
        raise SystemExit('BL out of range %X -> %X' % (src, dst))
    off &= 0x7FFFFF
    return struct.pack('<HH', 0xF000 | (off >> 12), 0xF800 | ((off >> 1) & 0x7FF))


def file_id(d, name):
    h = header(d)
    root = ndspy.fnt.load(bytes(d[h['fnt']:h['fnt'] + h['fnt_size']]))
    fid = root.idOf(name)
    if fid is None:
        raise SystemExit('file %s not found' % name)
    return fid


def file_span(d, fid):
    fat = header(d)['fat']
    return u32(d, fat + 8 * fid), u32(d, fat + 8 * fid + 4)


def read_file(d, name):
    s, e = file_span(d, file_id(d, name))
    return bytes(d[s:e])


def write_file_same_size(d, name, data):
    s, e = file_span(d, file_id(d, name))
    if e - s != len(data):
        raise SystemExit('%s changes size' % name)
    d[s:e] = data


def overlay(d, n):
    h = header(d)
    e = h['ovt9'] + 32 * n
    ovid, ram, size, bss, sinit, send, fid, flag = struct.unpack_from('<8I', d, e)
    if ovid != n:
        raise SystemExit('overlay table mismatch')
    if flag & 0x01000000:
        raise SystemExit('overlay %d is compressed' % n)
    s, en = file_span(d, fid)
    return dict(ram=ram, size=size, off=s, end=en)


def arm9_plain(d):
    h = header(d)
    a = bytes(d[h['arm9_off']:h['arm9_off'] + h['arm9_size']])
    mp = arm9_module_params(a, h['arm9_ram'])
    if u32(a, mp + 0x14):
        raise SystemExit('compressed ARM9 not handled here')
    return bytearray(a), mp


def find_arena(a, mp, ram):
    lst = u32(a, mp) - ram
    dest, size, bss = struct.unpack_from('<3I', a, lst)
    if dest != ITCM:
        raise SystemExit('first autoload block is not ITCM')
    end = dest + size + bss
    hits = [i for i in range(0, len(a) - 3, 4) if end <= u32(a, i) <= end + 0x40 and u32(a, i) % 0x20 == 0]
    if len(hits) != 1:
        raise SystemExit('ITCM arena start literal found %d times' % len(hits))
    return u32(a, hits[0]), hits[0]


def compile_cave(src, cave, defs, tab_bytes, work):
    obj = os.path.join(work, 'c.o')
    subprocess.run(['arm-none-eabi-gcc', '-mcpu=arm946e-s', '-mthumb', '-Os', '-ffreestanding', '-fno-builtin', '-nostdlib',
                    '-fno-common'] + ['-D%s=0x%X' % kv for kv in defs.items() if kv[0].isupper()] + ['-c', src, '-o', obj], check=True)
    syms_s = os.path.join(work, 'syms.s')
    with open(syms_s, 'w') as f:
        f.write('.syntax unified\n.thumb\n')
        for k, v in defs.items():
            if not k.isupper():
                f.write('.global %s\n.type %s, %%function\n.thumb_set %s, 0x%08X\n' % (k, k, k, v & ~1))
    sobj = os.path.join(work, 'syms.o')
    subprocess.run(['arm-none-eabi-as', '-mcpu=arm946e-s', syms_s, '-o', sobj], check=True)
    size = 0x100
    for _ in range(4):
        elf = os.path.join(work, 'c.elf')
        subprocess.run(['arm-none-eabi-ld', '-e', '0', '-Ttext=0x%08X' % cave, '--defsym', 'x4_tab=0x%08X' % (cave + size),
                        '-o', elf, obj, sobj], check=True)
        binp = os.path.join(work, 'c.bin')
        subprocess.run(['arm-none-eabi-objcopy', '-O', 'binary', '-j', '.text', elf, binp], check=True)
        code = open(binp, 'rb').read()
        new = (len(code) + 3) & ~3
        if new == size:
            break
        size = new
    syms = {}
    for line in subprocess.run(['arm-none-eabi-nm', elf], check=True, capture_output=True, text=True).stdout.splitlines():
        p = line.split()
        if len(p) == 3:
            syms[p[2]] = int(p[0], 16)
    if syms['x4_tab'] != cave + size:
        raise SystemExit('table address mismatch')
    dis = subprocess.run(['arm-none-eabi-objdump', '-d', elf], check=True, capture_output=True, text=True).stdout
    if 'bx\tpc' in dis or any('veneer' in k or 'from_thumb' in k for k in syms):
        raise SystemExit('linker veneer in the cave')
    return code + b'\0' * (size - len(code)) + tab_bytes, syms, dis


def install_cave(d, a, mp, blob, cave, lit):
    h = header(d)
    ram = h['arm9_ram']
    lst = u32(a, mp) - ram
    start = u32(a, mp + 8) - ram
    dest, size, bss = struct.unpack_from('<3I', a, lst)
    if bss:
        raise SystemExit('ITCM bss present')
    pad = cave - (dest + size)
    chunk = b'\0' * pad + blob
    chunk += b'\0' * ((-len(chunk)) % 0x20)
    n = len(chunk)
    a[start + size:start + size] = chunk
    lst += n
    struct.pack_into('<I', a, lst + 4, size + n)
    struct.pack_into('<I', a, mp, u32(a, mp) + n)
    struct.pack_into('<I', a, mp + 4, u32(a, mp + 4) + n)
    li = lit + (n if lit >= start + size else 0)
    if u32(a, li) != cave:
        raise SystemExit('arena literal moved')
    struct.pack_into('<I', a, li, dest + size + n)
    old_end = h['arm9_off'] + h['arm9_size']
    footer = bytes(d[old_end:old_end + 12]) if d[old_end:old_end + 4] == bytes.fromhex('2106c0de') else b''
    fat, fsz = h['fat'], h['fat_size']
    starts = [u32(d, fat + 8 * i) for i in range(fsz // 8) if u32(d, fat + 8 * i + 4) > u32(d, fat + 8 * i)]
    starts += [h['ovt9'], h['fnt'], h['fat'], u32(d, 0x58), u32(d, 0x30), u32(d, 0x68)]
    limit = min(s for s in starts if s > h['arm9_off'])
    moved = None
    if h['arm9_off'] + len(a) + len(footer) > limit and limit == h['ovt9']:
        used = u32(d, 0x80)
        dst = (used + 0x1FF) & ~0x1FF
        sz = h['ovt9_size']
        if dst + sz > len(d) or set(d[dst:dst + sz]) - {0xFF}:
            raise SystemExit('no free room at the ROM end for the overlay table')
        d[dst:dst + sz] = d[h['ovt9']:h['ovt9'] + sz]
        d[h['ovt9']:h['ovt9'] + sz] = b'\xff' * sz
        struct.pack_into('<I', d, 0x50, dst)
        struct.pack_into('<I', d, 0x80, dst + sz)
        moved = (h['ovt9'], dst)
        starts = [s for s in starts if s != h['ovt9']]
        limit = min(s for s in starts if s > h['arm9_off'])
    if h['arm9_off'] + len(a) + len(footer) > limit:
        raise SystemExit('ARM9 with the cave (%X) does not fit before 0x%X' % (len(a), limit))
    d[old_end:old_end + len(footer)] = b'\xff' * len(footer)
    d[h['arm9_off']:h['arm9_off'] + len(a)] = a
    d[h['arm9_off'] + len(a):h['arm9_off'] + len(a) + len(footer)] = footer
    struct.pack_into('<I', d, 0x2C, len(a))
    return dict(chunk=n, pad=pad, arena_literal=ram + li, arena_new=dest + size + n, arm9_size=len(a), room=limit - h['arm9_off'] - len(a) - len(footer), ovt_moved=moved, footer=footer.hex())


def crc16(data):
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc


def fix_header_crc(d):
    struct.pack_into('<H', d, 0x15E, crc16(d[:0x15E]))


def narc_put(blob, members):
    b = bytearray(blob)
    f = b.find(b'BTAF')
    n = u32(b, f + 8)
    g = b.find(b'GMIF')
    for i, m in members.items():
        s, e = struct.unpack_from('<II', b, f + 12 + 8 * i)
        if e - s != len(m):
            raise SystemExit('narc member %d size' % i)
        b[g + 8 + s:g + 8 + e] = m
    return bytes(b)
