import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
from mds import DS
import ptsave, pk4

GAMES = {
    'PT': dict(smg=0x021C07A0, mart=419, at=(3, 10), path=['RIGHT', 'UP', 'UP', 'UP'], back=['DOWN', 'DOWN', 'DOWN', 'LEFT'],
               save_down=2, save_touch=None, boot_a=6, start_count=None),
    'HG': dict(smg=0x021D2AF4, mart=500, at=(4, 10), path=['LEFT', 'LEFT', 'UP', 'UP'], back=['DOWN', 'DOWN', 'RIGHT', 'RIGHT'],
               save_down=None, save_touch=(124, 80), boot_a=8, start_count=5),
    'DP': dict(smg=0x021C59D4, mart=419, at=(3, 10), path=['RIGHT', 'UP', 'UP', 'UP'], back=['DOWN', 'DOWN', 'DOWN', 'LEFT'],
               save_down=int(os.environ.get('SAVE_DOWN', '2')), save_touch=None, boot_a=6, start_count=None, slot_bits=0),
}
G = dict(GAMES['PT'])


class Run:
    def __init__(self, rom, sav, shots, tag, idle=0):
        self.ds = DS(rom, sav)
        self.shots, self.tag, self.n = shots, tag, 0
        self.ds.run(600 + idle)
        for _ in range(G['boot_a']):
            self.ds.press('A', after=90)
        self.ds.run(200)
        self.base = self.find_base(sav)
        if ptsave.L['party'] is None:
            ptsave.L['party'] = self.find_party()

    def find_party(self):
        blk = self.ds.read(self.base, ptsave.L['gen'])
        for i in range(0, len(blk) - 8, 4):
            cap, n = struct.unpack_from('<ii', blk, i)
            if cap == 6 and 1 <= n <= 6 and pk4.is_plain(pk4.decrypt(blk[i + 8:i + 8 + 236])):
                return i
        raise SystemExit('party not found')

    def find_base(self, sav):
        import collections
        sv = open(sav, 'rb').read()
        b = ptsave.slot(sv)
        sv = sv[b:b + ptsave.L['gen']]
        ram = b''.join(self.ds.read(0x02000000 + k, 0x10000) for k in range(0x200000, 0x400000, 0x10000))
        votes = collections.Counter()
        for off in range(0, 0xCF00, 0x100):
            c = sv[off:off + 48]
            if len(set(c)) < 12:
                continue
            i = ram.find(c)
            if i >= 0:
                votes[0x02200000 + i - off] += 1
        return votes.most_common(1)[0][0]

    def shot(self, what):
        if self.shots:
            self.n += 1
            self.ds.png(os.path.join(self.shots, '%s-%02d-%s.png' % (self.tag, self.n, what)))

    def mg(self):
        return self.ds.read(self.base + ptsave.L['mg'], 0x12C + 260)

    def slot0(self):
        m = self.mg()
        return struct.unpack_from('<HH', m, ptsave.L.get('pgt', 256))

    def received(self):
        m = self.mg()
        return {i for i in range(2048) if m[i >> 3] >> (i & 7) & 1}

    def party(self):
        p = self.base + ptsave.L['party']
        cap, n = struct.unpack('<ii', self.ds.read(p, 8))
        mons = []
        for i in range(max(0, min(n, 6))):
            raw = self.ds.read(p + 8 + 236 * i, 236)
            mons.append(struct.unpack_from('<H', pk4.decrypt(raw), 8)[0])
        return cap, n, mons

    def exit_and_enter(self):
        self.ds.press('DOWN', hold=16, after=60)
        self.ds.press('DOWN', hold=16, after=200)
        self.ds.press('A', after=60)
        self.ds.press('RIGHT', hold=30, after=60)
        self.ds.press('LEFT', hold=30, after=60)
        self.ds.press('UP', hold=30, after=300)
        self.shot('entered')

    def talk(self):
        for k in G['path']:
            self.ds.press(k, hold=16, after=10)
        self.ds.press('UP', hold=6, after=20)
        seen = False
        for i in range(40):
            self.ds.run(5, 1)
            for _ in range(5):
                self.ds.run(5)
                v = self.ds.u32(G['smg'])
                if v:
                    seen = True
                    if ptsave.L['mg'] is None:
                        ptsave.L['mg'] = v - self.base
            if i == 3:
                self.shot('talk')
            if seen and not self.ds.u32(G['smg']):
                break
        self.ds.run(30)
        self.shot('after')
        for k in G['back']:
            self.ds.press(k, hold=16, after=10)
        self.ds.run(20)
        return seen

    def fill_party(self, count):
        p = self.base + ptsave.L['party']
        first = self.ds.read(p + 8, 236)
        for i in range(1, count):
            self.ds.write(p + 8 + 236 * i, first)
        self.ds.write(p + 4, struct.pack('<i', count))

    def set_count(self, count):
        self.ds.write(self.base + ptsave.L['party'] + 4, struct.pack('<i', count))

    def save_game(self, sav_out, menu_down):
        before = self.ds.save()
        if G['save_touch']:
            self.ds.touch(*G['save_touch'], after=60)
        else:
            self.ds.press('X', after=60)
            for _ in range(menu_down):
                self.ds.press('DOWN', after=10)
        self.shot('menu')
        if not G['save_touch']:
            self.ds.press('A', after=90)
        self.ds.press('A', after=90)
        for _ in range(12):
            self.ds.press('A', after=60)
        self.ds.run(300)
        self.shot('saved')
        self.ds.press('B', after=30)
        self.ds.press('B', after=30)
        after = self.ds.save()
        open(sav_out, 'wb').write(after)
        return after != before

    def close(self):
        self.ds.close()


def place(src, dst, received=()):
    d = ptsave.place(open(src, 'rb').read(), G['mart'], G['at'][0], G['at'][1], 0)
    d = ptsave.clear_pgts(d)
    if received:
        d = ptsave.set_received(d, received)
    open(dst, 'wb').write(d)


def table(path):
    rows = {}
    for ln in open(path):
        cid, typ, sp, key = ln.rstrip('\n').split('\t')
        rows[int(cid)] = int(sp)
    return rows


def main():
    game, rom, retail, sav0, tab, work = sys.argv[1:7]
    shots = sys.argv[7] if len(sys.argv) > 7 else None
    G.update(GAMES[game])
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    import build_pce4
    from games import GAMES as BG
    d = open(retail, 'rb').read(0x400000)
    a, _ = build_pce4.arm9_plain(d)
    G['smg'] = build_pce4.resolve(a, build_pce4.header(d)['arm9_ram'], BG[build_pce4.header(d)['code']])['smg']
    print('sMysteryGift 0x%08X' % G['smg'], flush=True)
    ptsave.use(game)
    T = table(tab)
    res = []

    def check(name, ok, info=''):
        res.append((name, bool(ok)))
        print('%s %s %s' % ('PASS' if ok else 'FAIL', name, info), flush=True)

    s = os.path.join(work, 'base.sav')
    place(sav0, s)

    r = Run(retail, s, shots, 'retail')
    if G['start_count']:
        r.set_count(G['start_count'])
    r.exit_and_enter()
    t0 = r.slot0()
    c0 = r.party()[1]
    r.talk()
    check('retail: no gift waits after entering the Mart', t0[0] == 0, str(t0))
    check('retail: talking at the deliveryman spot gives nothing', r.party()[1] == c0)
    r.close()

    r = Run(rom, s, shots, 'give')
    if G['start_count']:
        r.set_count(G['start_count'])
    r.exit_and_enter()
    typ, w = r.slot0()
    card = (w >> 2) - 1
    check('patched: a table gift waits in PGT slot 0 after entering the Mart', 0 < typ < 14 and card in T, 'card %d type %d' % (card, typ))
    check('patched: the PGT is marked as no Wonder Card slot', w & 3 == G.get('slot_bits', 3))
    c0 = r.party()[1]
    talked = r.talk()
    cap, n, mons = r.party()
    check('patched: the deliveryman script ran', talked)
    check('patched: party grew by one', n == c0 + 1, '%d -> %d' % (c0, n))
    check('patched: the new party member is the table species', mons and mons[-1] == T.get(card), 'species %s want %s' % (mons[-1:] , T.get(card)))
    check('patched: the card is marked received', card in r.received())
    if 'mark' in ptsave.L:
        mk = struct.unpack_from('<I', r.mg(), ptsave.L['mark'])[0]
        check('patched: PGT slot 0 is free or holds the next card after the gift', mk == 0 or (r.slot0()[1] >> 2) - 1 != card, 'mark %08x next %d' % (mk, (r.slot0()[1] >> 2) - 1))
    else:
        check('patched: PGT slot 0 is free after the gift', r.slot0()[0] == 0)
    s2 = os.path.join(work, 'after-gift.sav')
    changed = r.save_game(s2, G['save_down'])
    r.close()
    check('in-game save wrote the save', changed)
    check('save file keeps the received mark', card in ptsave.received(open(s2, 'rb').read()))
    first = card

    r = Run(rom, s2, shots, 'reload')
    r.exit_and_enter()
    typ, w = r.slot0()
    card = (w >> 2) - 1
    check('after reload: a different card waits', 0 < typ < 14 and card != first and card in T, 'card %d first %d' % (card, first))
    r.fill_party(6)
    r.talk()
    cap, n, mons = r.party()
    typ2, w2 = r.slot0()
    check('full party: nothing given', n == 6)
    check('full party: card not marked', card not in r.received())
    check('full party: the gift still waits in slot 0', typ2 == typ and w2 == w)
    s3 = os.path.join(work, 'full-wait.sav')
    changed = r.save_game(s3, G['save_down'])
    r.close()
    d3 = open(s3, 'rb').read()
    check('full party: saved with the gift still waiting', changed and struct.unpack_from('<HH', ptsave.pgt_slot0(d3), 0) == (typ, w))

    r = Run(rom, s3, shots, 'wait')
    r.set_count(5)
    r.exit_and_enter()
    check('after reload: the same waiting gift is offered', r.slot0() == (typ, w))
    r.talk()
    cap, n, mons = r.party()
    check('after reload with room: the waiting gift is given', n == 6 and card in r.received() and mons[-1] == T.get(card), 'n %d species %s' % (n, mons[-1:]))
    r.close()

    picks = set()
    for k in range(6):
        r = Run(rom, s, None, 'rand%d' % k, idle=37 * k)
        r.exit_and_enter()
        picks.add((r.slot0()[1] >> 2) - 1)
        r.close()
    check('random: six boots pick more than one card', len(picks) > 1, str(sorted(picks)))

    keep = sorted(T)[len(T) // 2]
    s4 = os.path.join(work, 'one-left.sav')
    place(sav0, s4, [c for c in T if c != keep])
    r = Run(rom, s4, shots, 'oneleft')
    r.exit_and_enter()
    check('each once: with one card left that card is offered', (r.slot0()[1] >> 2) - 1 == keep and r.slot0()[0] != 0, str(r.slot0()))
    r.close()

    s5 = os.path.join(work, 'none-left.sav')
    place(sav0, s5, list(T))
    r = Run(rom, s5, shots, 'noneleft')
    if G['start_count']:
        r.set_count(G['start_count'])
    r.exit_and_enter()
    c0 = r.party()[1]
    t5 = r.slot0()
    r.talk()
    check('all received: no gift waits', t5[0] == 0, str(t5))
    check('all received: nothing given', r.party()[1] == c0)
    r.close()

    p = sum(1 for _, ok in res if ok)
    print('TOTAL %d PASS %d FAIL' % (p, len(res) - p))
    return 0 if p == len(res) else 1


if __name__ == '__main__':
    sys.exit(main())
