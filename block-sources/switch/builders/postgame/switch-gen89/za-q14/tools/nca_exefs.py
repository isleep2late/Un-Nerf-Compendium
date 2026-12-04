"""nca_exefs <program.nca> <ticket.tik> <prod.keys> <out dir>: write the ExeFS (section 0, PFS0) of a titlekey-crypto
program NCA. UNTESTED DRAFT (2026-12-03), lane R4. For update NCAs whose RomFS BKTR layout hactool 1.4.0 rejects.
Key material is read in place and never printed or written."""
import sys, os, struct
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

def keys(path):
    K = {}
    for line in open(path):
        if '=' not in line: continue
        k, v = (x.strip() for x in line.split('=', 1))
        if all(c in '0123456789abcdefABCDEF' for c in v) and len(v) in (32, 64): K[k] = bytes.fromhex(v)
    return K

def main(nca, tik, kp, out):
    K = keys(kp); f = open(nca, 'rb')
    raw = f.read(0xC00); hk = K['header_key']; hdr = b''
    for s in range(6):
        d = Cipher(algorithms.AES(hk), modes.XTS(s.to_bytes(16, 'big'))).decryptor()
        hdr += d.update(raw[s * 0x200:(s + 1) * 0x200]) + d.finalize()
    assert hdr[0x200:0x204] == b'NCA3', 'header'
    gen = max(hdr[0x206], hdr[0x220]); rev = gen - 1 if gen else 0
    t = open(tik, 'rb').read(); assert t[0x281] == 0
    assert hdr[0x230:0x240] == t[0x2A0:0x2B0], 'rights id'
    e = Cipher(algorithms.AES(K['titlekek_%02x' % rev]), modes.ECB()).decryptor()
    tk = e.update(t[0x180:0x190]) + e.finalize()
    start, end = struct.unpack_from('<II', hdr, 0x240); fs = hdr[0x400:0x600]
    assert fs[0x4] == 3, 'section 0 is not AES-CTR'
    ctr0 = fs[0x140:0x148][::-1]
    pfs_off, pfs_size = struct.unpack_from('<QQ', fs, 0x8 + 0x38)
    base = start * 0x200
    def read(off, n):
        a = off & ~0xF; pad = off - a; m = (pad + n + 0xF) & ~0xF
        f.seek(base + a); c = f.read(m)
        d = Cipher(algorithms.AES(tk), modes.CTR(ctr0 + ((base + a) >> 4).to_bytes(8, 'big'))).decryptor()
        return (d.update(c) + d.finalize())[pad:pad + n]
    h = read(pfs_off, 0x10); assert h[:4] == b'PFS0', 'pfs0'
    n, st = struct.unpack_from('<II', h, 4)
    tab = read(pfs_off, 0x10 + n * 0x18 + st)
    data0 = pfs_off + 0x10 + n * 0x18 + st
    os.makedirs(out, exist_ok=False)
    for i in range(n):
        o, sz, no = struct.unpack_from('<QQI', tab, 0x10 + i * 0x18)
        nm = tab[0x10 + n * 0x18 + no:].split(b'\0')[0].decode()
        with open(os.path.join(out, nm), 'wb') as w:
            p = 0
            while p < sz:
                k = min(8 << 20, sz - p); w.write(read(data0 + o + p, k)); p += k
        print(nm, sz)

if __name__ == '__main__':
    main(*sys.argv[1:5])
