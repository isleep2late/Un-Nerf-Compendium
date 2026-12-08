import sys, os, json, struct
game, rom, out = sys.argv[1:4]
RP = '/home/gyarados/AI/is2l-cloud/results-logs/v105/takeall-g123/work/proofs'
os.environ['RS_GAME'] = game
sys.path.insert(0, os.path.join(RP, 'rs', 'emu'))
from pctest import *
FOFS, CLEAR, HAS = 0x1220, 0x804, 0x853
KEY, PCI = 0x5B0, 0x498
TICKET = 275
d = open(rom, 'rb').read()
i = d.find(bytes([0x47, TICKET & 255, TICKET >> 8, 1, 0]), 0x200000)
entry = 0x08000000 + i - 10
hooked = d.count(b'\x04' + struct.pack('<I', entry))
def start():
    t = T(rom, os.path.join(RP, 'rs', 'emu', game + '.sav'), os.path.join(RP, 'rs', 'emu', game + '-ow.state'))
    t.outside()
    return t
def flag(t, n):
    return (t.e.u8(sb1(t.e) + FOFS + n // 8) >> (n % 8)) & 1
def setflag(t, n, v):
    a = sb1(t.e) + FOFS + n // 8
    b = t.e.u8(a)
    t.e.wr(a, bytes([(b | (1 << (n % 8))) if v else (b & ~(1 << (n % 8)) & 255)]))
def pocket(t, ofs, n):
    r = t.e.rd(sb1(t.e) + ofs, 4 * n)
    return [struct.unpack('<HH', r[4 * k:4 * k + 4]) for k in range(n)]
def setpocket(t, ofs, n, items):
    items = (items + [(0, 0)] * n)[:n]
    t.e.wr(sb1(t.e) + ofs, b''.join(struct.pack('<HH', a, b) for a, b in items))
def tickets(t):
    return sum(q for it, q in pocket(t, KEY, 20) if it == TICKET), sum(q for it, q in pocket(t, PCI, 50) if it == TICKET)
def hof(t):
    inject(t.e, b'\x04' + struct.pack('<I', entry) + RELEASE_END, t.scr)
    t.e.run(5, 0)
    s, saw = t.settle(3000)
    return s
res = {'entry': hex(entry), 'hookCalls': hooked}
cases = {}
t = start(); setflag(t, HAS, 0); setpocket(t, KEY, 20, [])
f = hof(t); a = tickets(t)
f2 = hof(t); b = tickets(t)
cases['give_then_no_repeat'] = {'settle': [f, f2], 'first': a, 'second': b, 'hasFlag': flag(t, HAS), 'pass': f >= 0 and f2 >= 0 and a == (1, 0) and b == (1, 0) and flag(t, HAS) == 1}
t = start(); setflag(t, HAS, 0); setpocket(t, KEY, 20, [(it, 1) for it in list(range(259, 275)) + list(range(276, 280))])
f = hof(t); a = tickets(t)
cases['key_pocket_full'] = {'settle': f, 'tickets': a, 'hasFlag': flag(t, HAS), 'pass': f >= 0 and a == (0, 0) and flag(t, HAS) == 0}
setpocket(t, KEY, 20, [])
f = hof(t); a = tickets(t)
cases['retry_next_hof'] = {'settle': f, 'tickets': a, 'hasFlag': flag(t, HAS), 'pass': f >= 0 and a == (1, 0) and flag(t, HAS) == 1}
t = start(); setflag(t, HAS, 0); setpocket(t, KEY, 20, []); setpocket(t, PCI, 50, [(TICKET, 1)])
f = hof(t); a = tickets(t)
cases['ticket_in_pc'] = {'settle': f, 'tickets': a, 'hasFlag': flag(t, HAS), 'pass': f >= 0 and a == (0, 1) and flag(t, HAS) == 1}
res['cases'] = cases
res['pass'] = hooked >= 1 and all(c['pass'] for c in cases.values())
json.dump(res, open(out, 'w'), indent=1)
print(game, 'PASS' if res['pass'] else 'FAIL', json.dumps(res))
