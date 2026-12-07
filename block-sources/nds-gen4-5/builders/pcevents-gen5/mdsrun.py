import ctypes, struct, zlib, sys
LIB = '/home/gyarados/AI/is2l-cloud/results-logs/v105/natives/dsonline/out/linux/libmds.so'
K = dict(A=1, B=2, SELECT=4, START=8, RIGHT=16, LEFT=32, UP=64, DOWN=128, R=256, L=512, X=1024, Y=2048)


class Core:
    def __init__(self, rom, sav):
        self.l = l = ctypes.CDLL(LIB)
        l.mds_create.restype = ctypes.c_void_p
        l.mds_create.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint32]
        for n in ('mds_run_frame', 'mds_destroy'):
            getattr(l, n).argtypes = [ctypes.c_void_p]
        l.mds_set_keys.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        l.mds_read_mem.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_char_p, ctypes.c_uint32]
        l.mds_write_mem.argtypes = l.mds_read_mem.argtypes
        l.mds_video_buffer.restype = ctypes.c_void_p
        l.mds_video_buffer.argtypes = [ctypes.c_void_p, ctypes.c_int32, ctypes.POINTER(ctypes.c_uint32), ctypes.POINTER(ctypes.c_uint32)]
        l.mds_savedata_size.restype = ctypes.c_int64
        l.mds_savedata_size.argtypes = [ctypes.c_void_p]
        l.mds_savedata_read.restype = ctypes.c_int64
        l.mds_savedata_read.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint64]
        l.mds_set_rtc.argtypes = [ctypes.c_void_p] + [ctypes.c_int32] * 6
        self.h = l.mds_create(rom.encode(), sav.encode() if sav else None, 0)
        assert self.h, 'mds_create failed'

    def frames(self, n, keys=0):
        self.l.mds_set_keys(self.h, keys)
        for _ in range(n):
            self.l.mds_run_frame(self.h)
        self.l.mds_set_keys(self.h, 0)

    def press(self, key, hold=6, after=20):
        self.frames(hold, K[key])
        self.frames(after)

    def read(self, a, n):
        b = ctypes.create_string_buffer(n)
        self.l.mds_read_mem(self.h, a, b, n)
        return b.raw

    def write(self, a, data):
        self.l.mds_write_mem(self.h, a, data, len(data))

    def u32(self, a):
        return struct.unpack('<I', self.read(a, 4))[0]

    def png(self, path):
        rows = []
        for s in (0, 1):
            w, h = ctypes.c_uint32(), ctypes.c_uint32()
            p = self.l.mds_video_buffer(self.h, s, ctypes.byref(w), ctypes.byref(h))
            px = ctypes.string_at(p, w.value * h.value * 4)
            for y in range(h.value):
                row = bytearray(b'\0')
                for x in range(w.value):
                    b0, g, r, _ = px[(y * w.value + x) * 4:(y * w.value + x) * 4 + 4]
                    row += bytes((r, g, b0))
                rows.append(bytes(row))
        W = len(rows[0]) // 3
        def chunk(t, d):
            c = t + d
            return struct.pack('>I', len(d)) + c + struct.pack('>I', zlib.crc32(c))
        open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', W, len(rows), 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(b''.join(rows))) + chunk(b'IEND', b''))


def tap(c, x, y, hold=6, after=60):
    c.l.mds_touch.argtypes = [ctypes.c_void_p, ctypes.c_int32, ctypes.c_int32]
    for _ in range(hold):
        c.l.mds_touch(c.h, x, y)
        c.l.mds_run_frame(c.h)
    c.l.mds_touch(c.h, -1, -1)
    c.frames(after)


def snap(c):
    import ctypes as C
    c.l.mds_save_state_size.restype = C.c_uint64
    c.l.mds_save_state_size.argtypes = [C.c_void_p]
    c.l.mds_save_state.argtypes = [C.c_void_p, C.c_char_p, C.c_uint64]
    n = c.l.mds_save_state_size(c.h)
    b = C.create_string_buffer(n)
    c.l.mds_save_state(c.h, b, n)
    return b.raw


def restore(c, raw):
    import ctypes as C
    c.l.mds_load_state.argtypes = [C.c_void_p, C.c_char_p, C.c_uint64]
    return c.l.mds_load_state(c.h, raw, len(raw))
