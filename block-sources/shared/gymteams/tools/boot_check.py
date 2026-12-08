#!/usr/bin/env python3
import ctypes
import hashlib
import os
import sys
import tempfile

MGX = os.environ.get("MGX_LIB", "/home/gyarados/AI/is2l-cloud/v104-bless/natives/linux-x64/mgx/libmgx.so")
MDS_DIR = os.environ.get("MDS_PY", "/home/gyarados/AI/Games/is2l/bundle-2026-10-12/scratch/unnerf-easy")
os.environ.setdefault("MDS_LIB", "/home/gyarados/AI/is2l-cloud/v104-bless/natives/linux-x64/mds/libmds.so")
FRAMES = int(os.environ.get("BOOT_FRAMES", "1800"))


def mgx_frame(rom):
    L = ctypes.CDLL(MGX)
    V = ctypes.c_void_p
    L.mgx_create.restype = V
    L.mgx_create.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
    L.mgx_run_frame.argtypes = [V]
    L.mgx_set_keys.argtypes = [V, ctypes.c_uint32]
    L.mgx_destroy.argtypes = [V]
    L.mgx_video_buffer.restype = V
    L.mgx_video_buffer.argtypes = [V] + [ctypes.POINTER(ctypes.c_uint32)] * 4 + [ctypes.POINTER(ctypes.c_int32)]
    sav = os.path.join(tempfile.mkdtemp(), "x.sav")
    h = L.mgx_create(rom.encode(), sav.encode())
    for i in range(FRAMES):
        L.mgx_set_keys(h, 0)
        L.mgx_run_frame(h)
    w, hh, st, bpp = (ctypes.c_uint32() for _ in range(4))
    fmt = ctypes.c_int32()
    p = L.mgx_video_buffer(h, w, hh, st, bpp, fmt)
    raw = ctypes.string_at(p, st.value * hh.value)
    L.mgx_destroy(h)
    return raw


def mds_frame(rom):
    sys.path.insert(0, MDS_DIR)
    import mds
    sav = os.path.join(tempfile.mkdtemp(), "x.sav")
    m = mds.Mds(rom, sav)
    m.frame(FRAMES)
    return bytes(m.screen(0)[2]) + bytes(m.screen(1)[2])


def main():
    out = []
    for rom in sys.argv[1:]:
        raw = mds_frame(rom) if rom.endswith(".nds") else mgx_frame(rom)
        colors = len(set(raw[i:i + 2] for i in range(0, len(raw), 2)))
        out.append((hashlib.sha1(raw).hexdigest()[:12], colors, os.path.basename(rom)))
        print("%s colors=%d %s" % out[-1])
    if len(out) == 2:
        print("SAME FRAME" if out[0][0] == out[1][0] else "DIFFERENT FRAME")


if __name__ == "__main__":
    main()
