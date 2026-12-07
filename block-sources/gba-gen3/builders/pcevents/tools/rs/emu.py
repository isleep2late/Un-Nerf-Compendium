import ctypes, struct, os, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
L = ctypes.CDLL(os.path.join(HERE, 'libmgx.so'))
V = ctypes.c_void_p
L.mgx_create.restype = V; L.mgx_create.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
L.mgx_destroy.argtypes = [V]
L.mgx_run_frame.argtypes = [V]
L.mgx_set_keys.argtypes = [V, ctypes.c_uint32]
L.mgx_frame_count.argtypes = [V]; L.mgx_frame_count.restype = ctypes.c_uint32
L.mgx_read_mem.argtypes = [V, ctypes.c_uint32, ctypes.c_char_p, ctypes.c_uint32]
L.mgx_write_mem.argtypes = [V, ctypes.c_uint32, ctypes.c_char_p, ctypes.c_uint32]
L.mgx_rom_size.argtypes = [V]; L.mgx_rom_size.restype = ctypes.c_uint32
L.mgx_read_rom.argtypes = [V, ctypes.c_uint32, ctypes.c_char_p, ctypes.c_uint32]
L.mgx_write_rom.argtypes = [V, ctypes.c_uint32, ctypes.c_char_p, ctypes.c_uint32]
L.mgx_save_state_size.argtypes = [V]; L.mgx_save_state_size.restype = ctypes.c_uint64
L.mgx_save_state.argtypes = [V, ctypes.c_char_p, ctypes.c_uint64]
L.mgx_load_state.argtypes = [V, ctypes.c_char_p, ctypes.c_uint64]
HAS_FRAMESKIP = hasattr(L, 'mgx_set_frameskip')
if HAS_FRAMESKIP:
    L.mgx_set_frameskip.argtypes = [V, ctypes.c_int32]
A, B, SELECT, START, RIGHT, LEFT, UP, DOWN, R, LBTN = 1, 2, 4, 8, 16, 32, 64, 128, 256, 512

class Emu:
    def __init__(self, rom, sav):
        self.h = L.mgx_create(rom.encode(), sav.encode())
        if not self.h:
            raise RuntimeError('mgx_create failed')
        self.frames = 0
    def close(self):
        L.mgx_destroy(self.h); self.h = None
    def run(self, n=1, keys=0):
        L.mgx_set_keys(self.h, keys)
        for _ in range(n):
            L.mgx_run_frame(self.h)
        self.frames += n
    def press(self, keys, hold=6, rest=6):
        self.run(hold, keys); self.run(rest, 0)
    def rd(self, addr, n):
        b = ctypes.create_string_buffer(n)
        L.mgx_read_mem(self.h, addr, b, n)
        return b.raw
    def wr(self, addr, data):
        return L.mgx_write_mem(self.h, addr, bytes(data), len(data))
    def u8(self, a): return self.rd(a, 1)[0]
    def u16(self, a): return struct.unpack('<H', self.rd(a, 2))[0]
    def u32(self, a): return struct.unpack('<I', self.rd(a, 4))[0]
    def s16(self, a): return struct.unpack('<h', self.rd(a, 2))[0]
    def s32(self, a): return struct.unpack('<i', self.rd(a, 4))[0]
    def rom_size(self): return L.mgx_rom_size(self.h)
    def rrom(self, off, n):
        b = ctypes.create_string_buffer(n)
        L.mgx_read_rom(self.h, off, b, n)
        return b.raw
    def wrom(self, off, data):
        return L.mgx_write_rom(self.h, off, bytes(data), len(data))
    def save(self):
        n = L.mgx_save_state_size(self.h)
        b = ctypes.create_string_buffer(n)
        r = L.mgx_save_state(self.h, b, n)
        return b.raw
    def load(self, blob):
        return L.mgx_load_state(self.h, blob, len(blob))
    def frameskip(self, n):
        return L.mgx_set_frameskip(self.h, n)

import os as _os
GAME = _os.environ.get("RS_GAME", "ruby")
RAM = {
 'gPlayerParty': 0x03004360, 'gPlayerPartyCount': 0x03004350, 'gSaveBlock1': 0x02025734, 'gSaveBlock2': 0x02024EA4,
 'gMain': 0x03001770, 'gRngValue': 0x03004818, 'gSpecialVar_Result': 0x0202E8DC, 'gMapHeader': 0x0202E828,
 'gPaletteFade': 0x0202F388,
}
CB2_OVERWORLD = {"ruby": 0x080543A5, "sapphire": 0x080543A9}[GAME]
SCRIPT_ENV = 0x030005B8
SCRIPT_STATUS = 0x030005B0
VARS_OFS = 0x1340
ORDERS = ['GAEM','GAME','GEAM','GEMA','GMAE','GMEA','AGEM','AGME','AEGM','AEMG','AMGE','AMEG',
          'EGAM','EGMA','EAGM','EAMG','EMGA','EMAG','MGAE','MGEA','MAGE','MAEG','MEGA','MEAG']

def decrypt(rec):
    pid, otid = struct.unpack_from('<II', rec, 0)
    key = pid ^ otid
    words = struct.unpack_from('<12I', rec, 0x20)
    plain = b''.join(struct.pack('<I', w ^ key) for w in words)
    order = ORDERS[pid % 24]
    sub = {c: plain[i*12:(i+1)*12] for i, c in enumerate(order)}
    calc = sum(struct.unpack('<24H', plain)) & 0xFFFF
    stored = struct.unpack_from('<H', rec, 0x1C)[0]
    g = sub['G']; e = sub['E']; a = sub['A']
    return {
        'pid': pid, 'otid': otid, 'checksum_ok': calc == stored,
        'species': struct.unpack_from('<H', g, 0)[0], 'item': struct.unpack_from('<H', g, 2)[0],
        'exp': struct.unpack_from('<I', g, 4)[0], 'friendship': g[9],
        'moves': list(struct.unpack_from('<4H', a, 0)), 'pp': list(a[8:12]),
        'evs': list(e[0:6]),
        'level': rec[0x54] if len(rec) >= 100 else None,
        'hp': struct.unpack_from('<H', rec, 0x56)[0] if len(rec) >= 100 else None,
        'maxhp': struct.unpack_from('<H', rec, 0x58)[0] if len(rec) >= 100 else None,
        'stats': list(struct.unpack_from('<5H', rec, 0x5A)) if len(rec) >= 100 else None,
        'sanity_byte_1E': rec[0x1E],
    }

def set_evs(rec, evs):
    rec = bytearray(rec)
    pid, otid = struct.unpack_from('<II', rec, 0)
    key = pid ^ otid
    words = struct.unpack_from('<12I', rec, 0x20)
    plain = bytearray(b''.join(struct.pack('<I', w ^ key) for w in words))
    idx = ORDERS[pid % 24].index('E')
    plain[idx*12:idx*12+6] = bytes(evs)
    calc = sum(struct.unpack('<24H', plain)) & 0xFFFF
    struct.pack_into('<H', rec, 0x1C, calc)
    enc = b''.join(struct.pack('<I', w ^ key) for w in struct.unpack('<12I', plain))
    rec[0x20:0x50] = enc
    return bytes(rec)

def find_scratch(e):
    size = e.rom_size()
    off = (size // 0x1000 - 1) * 0x1000
    for _ in range(256):
        buf = e.rrom(off, 0x1000)
        if buf[0] in (0x00, 0xFF) and buf == bytes([buf[0]]) * 0x1000:
            return off
        off -= 0x1000
    return None

def inject(e, script, off=None):
    off = find_scratch(e) if off is None else off
    orig = e.rrom(off, len(script))
    e.wrom(off, script)
    e.wr(SCRIPT_ENV, bytes([0, 1, 0, 0]))
    e.wr(SCRIPT_ENV + 8, struct.pack('<I', 0x08000000 + off))
    e.wr(SCRIPT_STATUS, bytes([0]))
    return off, orig

def h16(v): return struct.pack('<H', v)
def givemon(sp, lv, item=0): return bytes([0x79]) + h16(sp) + bytes([lv]) + h16(item) + bytes(9)
def additem(it, n): return bytes([0x44]) + h16(it) + h16(n)
def setwildbattle(sp, lv, item=0): return bytes([0xB6]) + h16(sp) + bytes([lv]) + h16(item)
DOWILD = bytes([0xB7]); RELEASE_END = bytes([0x6C, 0x02])
def setvar(var, val): return bytes([0x16]) + h16(var) + h16(val)
def warp(group, num, x, y): return bytes([0x39, group, num, 0xFF]) + h16(x) + h16(y) + bytes([0x27])

def sb1(e): return RAM['gSaveBlock1']
def sb2(e): return RAM['gSaveBlock2']
def pos(e):
    p = sb1(e)
    x, y = struct.unpack('<hh', e.rd(p, 4))
    g, n = e.rd(p + 4, 2)
    return x, y, g, n
def party(e, i=0): return e.rd(RAM['gPlayerParty'] + 100 * i, 100)
def sha1(path): return hashlib.sha1(open(path, 'rb').read()).hexdigest()

L.mgx_video_buffer.restype = ctypes.c_void_p
L.mgx_video_buffer.argtypes = [V] + [ctypes.POINTER(ctypes.c_uint32)] * 4 + [ctypes.POINTER(ctypes.c_int32)]
def shot(e, path):
    import zlib
    w = ctypes.c_uint32(); h = ctypes.c_uint32(); st = ctypes.c_uint32(); bpp = ctypes.c_uint32(); fmt = ctypes.c_int32()
    p = L.mgx_video_buffer(e.h, w, h, st, bpp, fmt)
    raw = ctypes.string_at(p, st.value * h.value)
    rows = []
    for y in range(h.value):
        row = raw[y*st.value: y*st.value + w.value*bpp.value]
        if bpp.value == 4:
            rgb = bytearray()
            for x in range(w.value):
                rgb += row[x*4:x*4+3]
        else:
            rgb = bytearray()
            for x in range(w.value):
                v = row[x*2] | (row[x*2+1] << 8)
                if fmt.value == 3:
                    rgb += bytes([(v >> 11 & 31) << 3, (v >> 5 & 63) << 2, (v & 31) << 3])
                else:
                    rgb += bytes([(v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3])
        rows.append(b'\0' + bytes(rgb))
    def ch(t, d): 
        c = struct.pack('>I', len(d)) + t + d
        return c + struct.pack('>I', zlib.crc32(t + d))
    png = b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w.value, h.value, 8, 2, 0, 0, 0)) + ch(b'IDAT', zlib.compress(b''.join(rows))) + ch(b'IEND', b'')
    open(path, 'wb').write(png)
    return w.value, h.value, bpp.value, fmt.value

def set_pp(rec, pp):
    rec = bytearray(rec)
    pid, otid = struct.unpack_from('<II', rec, 0)
    key = pid ^ otid
    words = struct.unpack_from('<12I', rec, 0x20)
    plain = bytearray(b''.join(struct.pack('<I', w ^ key) for w in words))
    idx = ORDERS[pid % 24].index('A')
    plain[idx*12+8:idx*12+12] = bytes(pp)
    struct.pack_into('<H', rec, 0x1C, sum(struct.unpack('<24H', plain)) & 0xFFFF)
    rec[0x20:0x50] = b''.join(struct.pack('<I', w ^ key) for w in struct.unpack('<12I', plain))
    return bytes(rec)
