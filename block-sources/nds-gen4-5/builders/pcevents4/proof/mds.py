import ctypes, os, struct, zlib

LIB = '/home/gyarados/AI/is2l-cloud/results-logs/v105/natives/dsonline/out/linux/libmds.so'
K = dict(A=1, B=2, SELECT=4, START=8, RIGHT=16, LEFT=32, UP=64, DOWN=128, R=256, L=512, X=1024, Y=2048)


class DS:
    def __init__(self, rom, sav):
        self.l = l = ctypes.CDLL(LIB)
        l.mds_create.restype = ctypes.c_void_p
        l.mds_create.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint32]
        for f in ('mds_run_frame', 'mds_destroy'):
            getattr(l, f).argtypes = [ctypes.c_void_p]
        l.mds_set_keys.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        l.mds_touch.argtypes = [ctypes.c_void_p, ctypes.c_int32, ctypes.c_int32]
        l.mds_read_mem.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_char_p, ctypes.c_uint32]
        l.mds_write_mem.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_char_p, ctypes.c_uint32]
        l.mds_video_buffer.restype = ctypes.c_void_p
        l.mds_video_buffer.argtypes = [ctypes.c_void_p, ctypes.c_int32, ctypes.POINTER(ctypes.c_uint32), ctypes.POINTER(ctypes.c_uint32)]
        l.mds_savedata_size.restype = ctypes.c_int64
        l.mds_savedata_size.argtypes = [ctypes.c_void_p]
        l.mds_savedata_read.restype = ctypes.c_int64
        l.mds_savedata_read.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint64]
        l.mds_savedata_dirty.argtypes = [ctypes.c_void_p]
        l.mds_set_rtc.argtypes = [ctypes.c_void_p] + [ctypes.c_int32] * 6
        self.h = l.mds_create(rom.encode(), sav.encode(), 0)
        if not self.h:
            raise SystemExit('mds_create failed')
        self.frames = 0

    def run(self, n=1, keys=0):
        self.l.mds_set_keys(self.h, keys)
        for _ in range(n):
            self.l.mds_run_frame(self.h)
            self.frames += 1
        self.l.mds_set_keys(self.h, 0)

    def press(self, key, hold=6, after=20):
        self.run(hold, K[key] if isinstance(key, str) else key)
        self.run(after)

    def touch(self, x, y, hold=6, after=20):
        self.l.mds_touch(self.h, x, y)
        self.run(hold)
        self.l.mds_touch(self.h, -1, -1)
        self.run(after)

    def read(self, addr, n):
        b = ctypes.create_string_buffer(n)
        self.l.mds_read_mem(self.h, addr, b, n)
        return b.raw

    def write(self, addr, data):
        return self.l.mds_write_mem(self.h, addr, data, len(data))

    def u32(self, a):
        return struct.unpack('<I', self.read(a, 4))[0]

    def u16(self, a):
        return struct.unpack('<H', self.read(a, 2))[0]

    def save(self):
        n = self.l.mds_savedata_size(self.h)
        b = ctypes.create_string_buffer(n)
        self.l.mds_savedata_read(self.h, b, n)
        return b.raw

    def screen(self, i):
        w, h = ctypes.c_uint32(), ctypes.c_uint32()
        p = self.l.mds_video_buffer(self.h, i, ctypes.byref(w), ctypes.byref(h))
        return ctypes.string_at(p, w.value * h.value * 4), w.value, h.value

    def png(self, path):
        rows = []
        for i in (0, 1):
            px, w, h = self.screen(i)
            for y in range(h):
                r = bytearray(b'\0')
                line = px[y * w * 4:(y + 1) * w * 4]
                for x in range(w):
                    bgra = line[x * 4:x * 4 + 4]
                    r += bytes((bgra[2], bgra[1], bgra[0]))
                rows.append(bytes(r))
        raw = b''.join(rows)
        def chunk(t, d):
            return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
        png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, len(rows), 8, 2, 0, 0, 0))
        png += chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')
        open(path, 'wb').write(png)

    def close(self):
        self.l.mds_destroy(self.h)
