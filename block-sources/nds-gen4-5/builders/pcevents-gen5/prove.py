import sys, os, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mdsrun import Core, K, tap
from party import find_party, species
from games import GAMES

rom, sav, out, mode = sys.argv[1:5]
diag = mode != 'release'
G = GAMES[os.environ.get('GAME', 'b2us')]
PARTY = G['party']
ok = fail = 0


def check(c, m):
    global ok, fail
    if c:
        ok += 1
    else:
        fail += 1
    print(('PASS ' if c else 'FAIL ') + m)


def seq(c, s):
    for d, n in (x.split(':') for x in s.split(',')):
        c.frames(int(n), K[d]); c.frames(30)


c = Core(rom, sav)
c.frames(600)
for _ in range(10): c.press('A', 6, 100)
for _ in range(4): c.press('B', 6, 60)
c.frames(10)
seq(c, 'DOWN:40,LEFT:40,DOWN:80'); c.frames(5)
seq(c, 'LEFT:80,UP:40'); c.frames(5)
seq(c, 'UP:16,LEFT:120'); c.frames(5)
seq(c, 'DOWN:200'); c.frames(5)
seq(c, 'RIGHT:60,DOWN:120,RIGHT:60'); c.frames(65)
c.press('X', 6, 90)
tap(c, 65, 48, 6, 120)
tap(c, 60, 140, 6, 60)
tap(c, 200, 109, 6, 200)
c.frames(5)
c.press('A', 6, 60); c.press('A', 6, 400)
c.frames(60, K['UP']); c.frames(200)
seq(c, 'UP:80'); c.frames(5)
seq(c, 'UP:10'); c.frames(5)
seq(c, 'B:1'); c.frames(5)
seq(c, ','.join(['B:1'] * 20)); c.frames(5)
c.png(out + '-center.png')
hdr = c.read(PARTY, 8)
sp0 = [species(c.read(PARTY + 8 + k * 0xDC, 0xDC)) for k in range(6)]
check(hdr == bytes.fromhex('0600000006000000') and all(sp0[2:]), f'reached the Nimbasa Center with the save party at 0x{PARTY:x}: {sp0}')
seq(c, 'UP:10,LEFT:40'); c.frames(5)
if mode != 'fullparty':
    c.write(PARTY + 4, bytes([5]))
seq(c, 'LEFT:10,LEFT:3,A:6')
for i in range(18):
    c.press('A', 6, 120)
    if i == 3:
        c.png(out + '-talk.png')
c.png(out + '-end.png')
cnt = c.read(PARTY + 4, 1)[0]
sp = [species(c.read(PARTY + 8 + k * 0xDC, 0xDC)) for k in range(cnt)]
d = struct.unpack('<5I', c.read(G['diag'], 20)) if diag else None
print('party', cnt, sp, 'diag', [hex(x) for x in d] if d else '-')
tbl = {}
if os.environ.get('TABLE'):
    t = open(os.environ['TABLE'], 'rb').read()
    for i in range(struct.unpack_from('<I', t)[0]):
        cd = t[4 + i * 0xCC:4 + (i + 1) * 0xCC]
        tbl[struct.unpack_from('<H', cd, 0xB0)[0]] = struct.unpack_from('<H', cd, 0x1A)[0]
expect = os.environ.get('EXPECT', 'receive')
if expect == 'receive':
    check(cnt == 6 and sp[5] in tbl.values(), f'the deliveryman gave a table Pokemon into the free slot: species {sp[5] if cnt == 6 else None}')
    if diag:
        check(d[4] in tbl and tbl[d[4]] == sp[5], f'the card the hook added (id {d[4]}) is the Pokemon received')
    open(out + '-slot6.pk5', 'wb').write(c.read(PARTY + 8 + 5 * 0xDC, 0xDC))
elif expect == 'nothing':
    check(cnt == 5, f'no gift: the freed slot stays empty (party {cnt})')
    if diag:
        check(d[4] == 0, f'the hook added no card (id field {d[4]}, calls {d[0]}, exit {d[2]}, table count {d[3]})')
elif expect == 'full':
    check(cnt == 6 and sp[2:] == sp0[2:], f'full party: party unchanged {sp}')
    check(d[4] in tbl, f'the card was still added and waits (id {d[4]})')
if os.environ.get('SAVEOUT'):
    for _ in range(4): c.press('B', 6, 60)
    c.frames(60)
    c.press('X', 6, 90)
    tap(c, 65, 139, 6, 120)
    for _ in range(6): c.press('A', 6, 150)
    c.frames(600)
    c.png(out + '-saved.png')
    import ctypes
    n = c.l.mds_savedata_size(c.h)
    b = ctypes.create_string_buffer(n)
    c.l.mds_savedata_read(c.h, b, n)
    open(os.environ['SAVEOUT'], 'wb').write(b.raw)
print(f'RESULT pass={ok} fail={fail}')
sys.exit(1 if fail else 0)
