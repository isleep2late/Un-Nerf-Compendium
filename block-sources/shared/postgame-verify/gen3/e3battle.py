import sys, os, json, struct
P = '/home/gyarados/AI/is2l-cloud/results-logs/v105/takeall-g123/work/proofs/emerald/emu'
sys.path.insert(0, P)
from pctest import *
rom, out = sys.argv[1:3]
def h32(v): return struct.pack('<I', v)
def setv(v, x): return bytes([0x16]) + h16(v) + h16(x)
def mons(e, base):
    r = []
    for i in range(6):
        m = e.rd(base + 100 * i, 100)
        d = decrypt(m)
        r.append({'level': m[84], 'hp': struct.unpack('<H', m[86:88])[0], 'maxhp': struct.unpack('<H', m[88:90])[0], 'species': d['species'], 'item': d['item']})
    return r
def run(script, frames=900):
    t = T(rom, os.path.join(P, 'emerald.sav'), os.path.join(P, 'emerald-r101-setup.state'))
    t.outside()
    inject(t.e, script, t.scr)
    for i in range(frames):
        t.e.run(1, A if (i // 10) % 2 == 0 else 0)
        if t.e.u8(IN_BATTLE) and i > 60:
            break
    t.e.run(120, 0)
    r = {'inBattle': t.e.u8(IN_BATTLE), 'frames': i, 'enemy': mons(t.e, RAM['gEnemyParty'])}
    return t, r
res = {}
t, r = run(bytes([0x5C, 3]) + h16(265) + h16(0) + h32(0x08000000) + RELEASE_END)
res['roxanne'] = r
t, r = run(setv(0x40CE, 0) + setv(0x40CF, 0) + setv(0x8004, 0) + bytes([0x25]) + h16(0xEF) + bytes([0x27]) + RELEASE_END, 4000)
res['tower'] = r
print('tower', r['inBattle'], r['frames'], hex(t.e.u32(RAM['gMain'] + 4)), t.e.u8(SCRIPT_STATUS))
json.dump(res, open(out, 'w'), indent=1)
lv = lambda k: [x['level'] for x in res[k]['enemy'] if x['maxhp']]
ok = res['roxanne']['inBattle'] and lv('roxanne') == [255] * 6 and res['tower']['inBattle'] and lv('tower') and all(x == 255 for x in lv('tower'))
print('roxanne', res['roxanne']['inBattle'], lv('roxanne'), '| tower', res['tower']['inBattle'], lv('tower'))
print('RESULT', 'PASS' if ok else 'FAIL')
