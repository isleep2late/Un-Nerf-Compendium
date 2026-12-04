#!/usr/bin/env python3
"""Lane K4 copy of lane W3-gen4-5's dump_live.py (hack keys; the hack's own table path goes into the dump).
Lane W3-gen4-5: dump what the unicorn harness needs from a LIVE build (venv python: needs ndspy).
usage: dump_live.py gen4|gen5 <hack key> <base rom> <out.json>  -- builds the all-blocks LIVE ROM in memory, then writes the
memory images (ARM9 static, ITCM image, the hooked overlays) and the archive members the hook reads."""
import json, os, struct, sys, base64

HERE = os.path.dirname(os.path.abspath(__file__))
LANE = os.path.join(HERE, '..')


def b64(x):
    return base64.b64encode(bytes(x)).decode()


def main():
    gen, key, base, out = sys.argv[1:5]
    sys.dont_write_bytecode = True
    src = open(base, 'rb').read()
    if gen == 'gen4':
        sys.path.insert(0, os.path.join(LANE, 'gen4'))
        import live_hack4 as LV
        d, info = LV.build(src, list(LV.H.BLOCKS), key, 'LIVE')
        d = bytearray(d)
        C6 = LV.B7.C6
        f = info['live']['facts']
        a9 = C6.load(d, 'arm9')
        regs = {'arm9': (a9['ram'], a9['data'])}
        m = C6.load(d, f['fac_module'])
        regs[f['fac_module']] = (m['ram'], m['data'])
        A, ram = a9['data'], a9['ram']
        from g4lib import fnt_id, read_file, Narc
        trp = Narc(read_file(d, fnt_id(d, f['trp_path']))).files
        bt = Narc(read_file(d, fnt_id(d, f['bt_path']))).files
        game = info['name']
    else:
        sys.path.insert(0, os.path.join(LANE, 'gen5'))
        import live_hack5 as LV
        d, info = LV.build(src, LV.H.blocks_for(key), key, 'LIVE')
        f = info['live']['facts']
        rom = LV.Rom(bytearray(d))
        c = LV.C6.Caps(rom, LV.BLZ)
        A, ram = c.arm9, c.a9_ram
        regs = {'arm9': (ram, A)}
        for k in f['fac_ovs']:
            regs['ov%d' % k] = (c.ov[k]['ram'], c.ov[k]['data'])
        trp = LV.narc_parse(rom.file(f['trp_path']))[0]
        bt = {a: LV.narc_parse(rom.file(p))[0] for a, p in f['set_paths'].items()}
        game = info['game']
    mp = A.find(bytes.fromhex('2106c0dedec00621')) - 0x1C
    lst = struct.unpack_from('<I', A, mp)[0] - ram
    start = struct.unpack_from('<I', A, mp + 8)[0] - ram
    dest, size = struct.unpack_from('<2I', A, lst)
    itcm = A[start:start + size]
    J = dict(game=game, gen=gen, key=key, table=info['live']['table'], table_report=info['live']['table_report'], facts={k: v for k, v in f.items() if k not in ('hooks',)},
             live={k: v for k, v in info['live'].items() if k != 'facts'},
             regs={k: [r, b64(b)] for k, (r, b) in regs.items()}, itcm=[dest, b64(itcm)],
             trp={str(t): b64(trp[t]) for (a, b, th) in [r[:3] for r in f['rem']] for t in (a, a + 1, b)})
    if gen == 'gen4':
        J['sets'] = {str(f['bt']): {str(i): b64(bt[i]) for i in range(0, 64)}}
    else:
        J['sets'] = {str(a): {str(i): b64(fl[i]) for i in range(0, min(64, len(fl)))} for a, fl in bt.items()}
    json.dump(J, open(out, 'w'))
    print(game, 'dumped', out)


if __name__ == '__main__':
    main()
