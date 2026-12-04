"""mknso_z2.py (lane Z2 copy of W5 mknso.py; only the data size differs: 0x2000) - wrap the LIVE blob in a minimal uncompressed NSO (exefs "subsdk9"). UNTESTED DRAFT.

Module layout (live_cfg): text 0x0000-0x8000 (RX), ro 0x8000-0x9000 (R), data 0x9000-0xA000 (RW), no bss.
  text+0x00  u32 0, u32 0x10 (MOD0 offset; rtld reads it at module base + 4)
  text+0x08  'IS2LLIVE'
  text+0x10  MOD0: magic, dynamic, bss start, bss end, eh_frame_hdr start, end, module object (all relative to MOD0)
  text+0x30  u32 layout version, u32 blob size
  text+0x40  the blob (is2l_dispatch at +0)
  ro+0x000   module name record (u32 0, u32 len, name)
  ro+0x100   dynsym: one null Elf64_Sym (24 bytes)
  ro+0x180   dynstr: "\\0"
  ro+0x200   dynamic: DT_HASH, DT_STRTAB, DT_SYMTAB, DT_STRSZ, DT_SYMENT, DT_NULL
  ro+0x300   SysV hash: nbucket 1, nchain 1, bucket[0] 0, chain[0] 0 (rtld's symbol lookup finds nothing here)
  data+0x000 rtld's ModuleObject for this module (rtld writes it; main's common routine identifies the module by it)
  data+0x200 the LIVE state (live_switch.c State)
No relocations, no imports, no exports, no init/fini: rtld only registers the module (Sword 1.3.1 rtld 0x440-0x58c:
svcQueryMemory walk over RX CodeStatic regions, MOD0 check, bss clear, ModuleObject at MOD0 + module_object,
Initialize(dynamic), append to the module list; module_base at ModuleObject+0x20, read back at 0x604)."""
import struct, hashlib

class C:  # lane Z2 layout: text 0x8000 (RX), ro 0x1000 (R), data 0x2000 (RW: ModuleObject + State with the LA record)
    TEXT_SIZE = 0x8000; RO_OFF = 0x8000; DATA_OFF = 0x9000; BLOB_OFF = 0x40; DATA_SIZE = 0x2000
TEXT_SIZE, RO_OFF, DATA_OFF, BLOB_OFF, DATA_SIZE = C.TEXT_SIZE, C.RO_OFF, C.DATA_OFF, C.BLOB_OFF, C.DATA_SIZE

NAME = b'is2l-livegen.nss'


def build(blob, game):
    T, R, D = C.TEXT_SIZE, 0x1000, C.DATA_SIZE
    text = bytearray(T)
    mod0 = 0x10
    struct.pack_into('<II', text, 0, 0, mod0)
    text[8:16] = b'IS2LLIVE'
    dyn = C.RO_OFF + 0x200
    end = C.DATA_OFF + D
    struct.pack_into('<4s6i', text, mod0, b'MOD0', dyn - mod0, end - mod0, end - mod0,
                     C.RO_OFF - mod0, C.RO_OFF - mod0, C.DATA_OFF - mod0)
    struct.pack_into('<II', text, 0x30, 1, len(blob))
    assert C.BLOB_OFF + len(blob) <= T
    text[C.BLOB_OFF:C.BLOB_OFF + len(blob)] = blob
    ro = bytearray(R)
    struct.pack_into('<II', ro, 0, 0, len(NAME)); ro[8:8 + len(NAME)] = NAME
    sym, strt, hsh = C.RO_OFF + 0x100, C.RO_OFF + 0x180, C.RO_OFF + 0x300
    ents = [(4, hsh), (5, strt), (6, sym), (10, 1), (11, 24), (0, 0)]
    for k, (t, v) in enumerate(ents):
        struct.pack_into('<qQ', ro, 0x200 + 16 * k, t, v)
    struct.pack_into('<IIII', ro, 0x300, 1, 1, 0, 0)
    data = bytearray(D)
    segs = [bytes(text), bytes(ro), bytes(data)]
    h = bytearray(0x100)
    h[0:4] = b'NSO0'
    foff = 0x100
    offs = []
    for i, (seg, moff) in enumerate(zip(segs, (0, C.RO_OFF, C.DATA_OFF))):
        offs.append(foff)
        struct.pack_into('<III', h, 0x10 + 0x10 * i, foff, moff, len(seg))
        foff += len(seg)
    struct.pack_into('<I', h, 0x3C, 0)                           # bss
    mid = hashlib.sha256(b'is2l-livegen-z2:' + game.encode() + b':' + hashlib.sha256(bytes(text)).digest()).digest()
    h[0x40:0x60] = mid[:0x20]
    struct.pack_into('<III', h, 0x60, len(segs[0]), len(segs[1]), len(segs[2]))
    struct.pack_into('<II', h, 0x88, 0, 0)                       # api info
    struct.pack_into('<II', h, 0x90, 0x180, 1)                   # dynstr (ro-relative)
    struct.pack_into('<II', h, 0x98, 0x100, 24)                  # dynsym (ro-relative)
    for i, seg in enumerate(segs):
        h[0xA0 + 0x20 * i:0xC0 + 0x20 * i] = hashlib.sha256(seg).digest()
    # flags 0x38: check the segment hashes (stored above); no compression
    struct.pack_into('<I', h, 0x0C, 0x38)
    out = bytes(h) + b''.join(segs)
    return out, {'module_id': mid[:0x20].hex().upper(), 'size': len(out), 'blob': len(blob),
                 'text_sha256': hashlib.sha256(segs[0]).hexdigest()}
