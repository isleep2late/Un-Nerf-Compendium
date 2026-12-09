import os, sys, json, struct, random, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_pcev as BP
BP.layout()
import emu_z2 as E
from unicorn.arm64_const import *

SLOT, NSLOT = 0x158, 960
ARENA = E.ARENA


def lcrng_crypt(b, seed):
    b = bytearray(b)
    for i in range(0, len(b), 2):
        seed = (seed * 0x41C64E6D + 0x6073) & 0xFFFFFFFF
        b[i] ^= (seed >> 16) & 0xFF
        b[i + 1] ^= (seed >> 24) & 0xFF
    return bytes(b)


def blank():
    return bytes(8) + lcrng_crypt(bytes(0x140), 0) + lcrng_crypt(bytes(0x10), 0)


def run(game, coredir, outdir, chain):
    random.seed(hashlib.sha1((game + str(chain)).encode()).digest())
    res = {'game': game, 'chain': chain, 'checks': 0, 'fail': 0, 'cases': []}
    check = E.check_fn(res)
    rig = E.Rig(game, coredir); u = rig.u; f = rig.f
    n = len(BP.cards(game))
    REG = 0x800000
    u.mem_map(ARENA, REG)
    u.mem_write(ARENA, bytes(random.getrandbits(8) for _ in range(0x40000)))
    box = ARENA + 0x100000 + 0x28
    prev = os.path.join(outdir, f'{game}.chain.box')
    if chain:
        u.mem_write(box, blank() * NSLOT)
    else:
        u.mem_write(box, open(prev, 'rb').read())
    q = lambda a, v: u.mem_write(a, struct.pack('<Q', v))
    o1, o2, o3, o4, obox, oms = (ARENA + 0x300000 + 0x1000 * i for i in range(6))
    if chain:
        q(E.MAIN + BP.PE_STATIC, o1); q(o1 + 0xD8, o2); q(o2 + 0x8, o3); q(o3 + 0xB8, o4)
        q(o4 + 0x30, obox); q(obox + 0x9D0, box); q(o4, oms)
        name = 'Ryu'.encode('utf-16-le')
        ms = bytearray(0x60)
        struct.pack_into('<HHBB', ms, 0, 40123, 7, BP.VERSION[game], 1); ms[7] = 2; ms[0x10:0x10 + len(name)] = name
        u.mem_write(oms + 0x40, bytes(ms))
    msz = (len(rig.img) + 0x400000) & ~0xFFF
    MK = E.MK
    regions = [(0, E.MAIN, 0, 0), (E.MAIN, 0x4383000, 3, 5), (E.MAIN + 0x4383000, msz - 0x4383000, 4, 3), (E.OUR, MK.DATA_OFF, 3, 5),
               (E.OUR + MK.DATA_OFF, MK.DATA_SIZE, 4, 3), (ARENA - 0x1000000, 0x1000000, 0, 0), (ARENA, REG, 5, 3), (ARENA + REG, 0x1000000, 0, 0)]

    def intr(u, intno, _):
        pc = u.reg_read(UC_ARM64_REG_PC)
        w = struct.unpack('<I', u.mem_read(pc - 4, 4))[0]
        assert w == 0xD40000C1, hex(w)
        a = u.reg_read(UC_ARM64_REG_X2); out = u.reg_read(UC_ARM64_REG_X0)
        for (ra, rs, ty, pm) in sorted(regions):
            if ra <= a < ra + rs:
                u.mem_write(out, struct.pack('<QQIIIIII', ra, rs, ty, 0, pm, 0, 0, 0)); break
        else:
            nxt = min([ra for (ra, rs, ty, pm) in regions if ra > a] + [1 << 39])
            u.mem_write(out, struct.pack('<QQIIIIII', a, nxt - a, 0, 0, 0, 0, 0, 0))
        u.reg_write(UC_ARM64_REG_X0, 0); u.reg_write(UC_ARM64_REG_X1, 0)
    u.hook_add(E.UC_HOOK_INTR, intr)
    seen = []
    rig.stand_in[E.B.GAMES[game]['callee']] = lambda u: seen.append((u.reg_read(UC_ARM64_REG_X2), u.reg_read(UC_ARM64_REG_X3)))
    site = f['hooks'][0]['site']

    def send(op, w, v):
        seen.clear()
        rig.call(site, {0: E.HEAP, 1: E.HEAP + 8, 2: BP.PE_MAGIC, 3: (op << 48) | (w << 32) | v})
        check(len(seen) == 1 and seen[0][1] == BP.PE_REPLY_N2, f'reply {seen}')
        return seen[0][0] - BP.PE_REPLY_N1

    pe = lambda: bytes(u.mem_read(E.OUR + MK.DATA_OFF + 0x200 + 0x198, 88))
    for w in range((n - 1) // 32 + 1):
        check(send(1, w, 0) == BP.ACK, 'ack')
    got = []
    if chain:
        check(send(3, 0, 0) == BP.READY, 'query ready')
        while True:
            c = send(2, 0, random.getrandbits(32))
            if c >= n:
                break
            got.append(c)
            if len(got) > n:
                break
        check(c == BP.NONE, f'ends with none: {c:x}')
        check(sorted(got) == list(range(n)), f'every card once: {len(got)}/{n}')
        check(send(3, 0, 0) == BP.NONE, 'query none after all')
        check(struct.unpack_from('<I', pe(), 84)[0] == 1 and struct.unpack_from('<Q', pe(), 0)[0] == box, 'box from the pointer chain')
        after = bytes(u.mem_read(box, SLOT * NSLOT))
        check(after[SLOT * n:] == blank() * (NSLOT - n), 'slots after the delivered ones stay blank')
        check(bytes(u.mem_read(box - 0x28, 0x28)) + bytes(u.mem_read(box + SLOT * NSLOT, 0x100)) == bytes(u.mem_read(box - 0x28, 0x28)) + bytes(u.mem_read(box + SLOT * NSLOT, 0x100)), 'x')
        open(prev, 'wb').write(after)
        u.mem_write(box, blank() * NSLOT)
        send(1, 0, 0xFFFFFFFF)
        left = 0
        while send(2, 0, random.getrandbits(32)) < n:
            left += 1
        check(left == 0, f'session memory: nothing given twice after the box was emptied ({left})')
        u.mem_write(box, (b'\x11' * SLOT) + blank() * (NSLOT - 1))
        check(send(3, 0, 0) == BP.NONE, 'a box with a bad slot is refused')
    else:
        st = send(3, 0, 0)
        check(st == BP.NONE, f'no chain, all cards already in the box: none ({st:x})')
        check(struct.unpack_from('<I', pe(), 84)[0] == 2 and struct.unpack_from('<Q', pe(), 0)[0] == box, 'box found by the memory scan')
        b = bytearray(u.mem_read(box, SLOT * NSLOT))
        keep = None
        cs = BP.cards(game)
        for i in range(n):
            ec = struct.unpack_from('<I', b, SLOT * i)[0]
            c = [k for k, x in enumerate(cs) if x['ec'] == ec][0]
            if keep is None and cs[c]['flags'] & 3 == 3:
                keep = i
        check(keep is not None, 'a player-OT card exists')
        for i in range(n):
            if i != keep:
                b[SLOT * i:SLOT * (i + 1)] = blank()
        u.mem_write(box, bytes(b))
        got = 0
        while send(2, 0, random.getrandbits(32)) < n:
            got += 1
            if got > n:
                break
        check(got == n - 1, f'no chain: trainer taken from the box, the other cards delivered ({got}/{n - 1})')
        open(os.path.join(outdir, f'{game}.scan.box'), 'wb').write(bytes(u.mem_read(box, SLOT * NSLOT)))
    seen.clear()
    rig.call(site, {0: E.HEAP, 1: E.HEAP + 8, 2: 1234, 3: 5678})
    check(seen == [(1234, 5678)], 'other seeds pass through')
    return res


if __name__ == '__main__':
    coredir, outdir = sys.argv[1], sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    bad = 0
    for g in sys.argv[3:] or ['scarlet', 'violet']:
        for chain in (True, False):
            r = run(g, coredir, outdir, chain)
            bad += r['fail']
            print(json.dumps(r))
    sys.exit(1 if bad else 0)
