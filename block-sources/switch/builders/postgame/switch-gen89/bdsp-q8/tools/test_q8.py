"""test_q8 <build folder made by q8build.py build> : build-gate checks (no game run).
romfs: every untouched Unity object identical to retail; every touched script label resolves every label it jumps to or
calls, every command id is a game command; tables have the intended shapes. exefs: IPS applied to a copy of the clean
main (after the Compendium base IPS) equals the recipe rows; CalcTool.CalcLevel / GetMinExp run in unicorn for all
curves and levels."""
import sys, os, json, struct, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import q8build as Q, evpatch, bdsp_blocks as BB
import UnityPy
OUT = sys.argv[1]
res = {'checks': 0, 'fail': []}
def ok(c, msg):
    res['checks'] += 1
    if not c: res['fail'].append(msg)

def objs(path):
    env = UnityPy.load(path); d = {}
    for o in env.objects:
        if o.type.name == 'MonoBehaviour':
            d[o.read().name] = o.read_typetree()
    return d

JUMPERS = ('_JUMP', '_CALL', '_IF_FLAGON_JUMP', '_IF_FLAGOFF_JUMP', '_IF_FLAGON_CALL', '_IF_FLAGOFF_CALL', '_IFVAL_JUMP',
           '_IFVAL_CALL', '_IFWK_JUMP', '_IFWK_CALL', '_CASE_JUMP')
for game in Q.GAMES:
    tid = Q.GAMES[game]['tid']
    for fkey, rel in Q.BB.RF.items():
        p = os.path.join(OUT, game, 'atmosphere/contents', tid, 'romfs', rel)
        if not os.path.exists(p): continue
        new, old = objs(p), objs(Q.retail_path(game, fkey))
        changed = sorted(n for n in old if json.dumps(old[n], sort_keys=True) != json.dumps(new.get(n), sort_keys=True))
        ok(set(new) == set(old), f'{game} {fkey}: object set changed')
        res.setdefault('changed_objects', {})[f'{game}/{fkey}'] = changed
        if fkey == 'ev_script':
            E = evpatch.enums()
            def probs(tree_all, n):
                labels = {s['Label'] for t in tree_all.values() if 'Scripts' in t for s in t['Scripts']}
                s = evpatch.Script(tree_all[n]); P = []
                for sc in tree_all[n]['Scripts']:
                    for c in sc['Commands']:
                        if not c['Arg']: continue
                        cid = int(c['Arg'][0]['data'])
                        if cid not in E['cmd_r']: P.append(f'{n}/{sc["Label"]}: unknown command {cid}'); continue
                        if E['cmd_r'][cid] in JUMPERS:
                            tgt = [a for a in c['Arg'][1:] if int(a['argType']) == 5]
                            if not (tgt and tree_all[n]['StrList'][int(tgt[-1]['data'])] in labels):
                                P.append(f'{n}/{sc["Label"]}: unresolved {s.fmt(c)}')
                return P
            for n in changed:
                retail = set(probs(old, n)); now = probs(new, n)
                res.setdefault('retail_script_oddities_kept', set()).update(retail)
                for x in now: ok(x in retail, 'new problem: ' + x)
                res['checks'] += len(new[n]['Scripts'])
            res.setdefault('new_labels', {})[game] = sorted(l for t in new.values() if 'Scripts' in t for l in (x['Label'] for x in t['Scripts']) if l.startswith(('is2l_', 'ev_d27r0101_is2l')))
        if fkey == 'masterdatas':
            T = new['TrainerTable']
            ok(len(T['TrainerData']) == len(T['TrainerPoke']) == BB.FIRST_NEW_TRAINER + 13 * 5 * BB.TEAMS_PER_LEADER, 'trainer count')
            ok(all(T['TrainerPoke'][i]['ID'] == i for i in range(len(T['TrainerPoke']))), 'trainer poke ids')
            lv = sorted({T['TrainerPoke'][i]['P1Level'] for i in range(BB.FIRST_NEW_TRAINER, len(T['TrainerPoke']))})
            res.setdefault('rematch_levels', {})[game] = lv
            tw = new['TowerTrainerTable']['TrainerPoke']
            res.setdefault('tower_levels', {})[game] = sorted({r['Level'] for r in tw})
            k = [r for r in new['PlaceData_D27R0101']['Data'] if r['ID'] == 'D27R0101_KABAN_02'][0]
            ok(k['TalkLabel'] == 'ev_d27r0101_is2l_kaban' and k['Work'] == BB.FLAG_KABAN, 'briefcase placement')
        if fkey == 'personal':
            g = new['GrowTable']['Data']
            ok(all(len(d['exps']) == 256 for d in g), 'grow table 256')
            res.setdefault('grow_255', {})[game] = [d['exps'][255] for d in g]
        if fkey == 'dig':
            D = {r['itemId']: r for r in new['DepositItemRawData']['Deposit']}
            res.setdefault('fossil_ratios', {})[game] = {'skull': [D[34]['ratio%d' % i] for i in range(1, 7)], 'armor': [D[33]['ratio%d' % i] for i in range(1, 7)]}

    # exefs
    img, segs, bid = Q.image(game)
    base = Q.ipsapply.apply_ips32(bytearray(img), Q.base_ips(game))
    pat = bytearray(base); rows = []
    for b in BB.CODE:
        ip = os.path.join(OUT, game, 'atmosphere/exefs_patches', BB.EXEFS_FOLDER[b], bid + '.ips')
        if not os.path.exists(ip): continue
        pat = Q.ipsapply.apply_ips32(pat, open(ip, 'rb').read())
        r, _ = Q.recipe_rows(game, b); rows += r
    for r in rows:
        ok(bytes(base[r['addr']:r['addr'] + len(r['retail']) // 2]).hex() == r['retail'], f'{game}: base IPS touches {r["addr"]:#x}')
        ok(bytes(pat[r['addr']:r['addr'] + len(r['patched']) // 2]).hex() == r['patched'], f'{game}: row {r["addr"]:#x}')
    ok(sum(1 for a, b in zip(base, pat) if a != b) <= sum(len(r['patched']) // 2 for r in rows), f'{game}: stray bytes')

    # unicorn: CalcTool.CalcLevel loop + GrowTableExtensions.GetMinExp, retail vs patched
    from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM, UC_HOOK_CODE
    from unicorn.arm64_const import UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X19, UC_ARM64_REG_SP, UC_ARM64_REG_X30, UC_ARM64_REG_PC
    grow = objs(os.path.join(OUT, game, 'atmosphere/contents', tid, 'romfs', BB.RF['personal']))['GrowTable']['Data']
    calc = Q.reloc(game, 0x24AD14C); calc_end = Q.reloc(game, 0x24AD1A0)
    gme = Q.reloc(game, 0x24A0880)
    EMU = {}
    def run(code, start, end, regs, table):
        key = id(code)
        if key not in EMU:
            mu = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
            mu.mem_map(0, (len(code) + 0xFFFF) & ~0xFFFF); mu.mem_write(0, bytes(code))
            mu.mem_map(0x60000000, 0x100000); EMU[key] = mu
        mu = EMU[key]; D = 0x60000000
        arr = struct.pack('<QQQI', 0, 0, 0, len(table)) + b'\0' * 4 + b''.join(struct.pack('<I', v) for v in table)
        mu.mem_write(D + 0x1000, arr); mu.mem_write(D, struct.pack('<QQQ', 0, 0, D + 0x1000))
        mu.reg_write(UC_ARM64_REG_SP, D + 0x80000)
        mu.reg_write(UC_ARM64_REG_X0, D); mu.reg_write(UC_ARM64_REG_X30, 0x7FFFFFF0)
        for k, v in regs.items(): mu.reg_write(k, v)
        mu.emu_start(start, end, count=20000)
        return mu.reg_read(UC_ARM64_REG_X0) & 0xFFFFFFFF
    nchk = 0
    for d in grow:
        T = d['exps']
        for n in range(1, 256):
            for e in {T[n], T[n] + 1, (T[n + 1] - 1) if n < 255 else T[n] + 10**6}:
                got = run(pat, calc, calc_end, {UC_ARM64_REG_X19: e}, T)
                ok(got == n, f'{game} CalcLevel exp {e} -> {got}, want {n}'); nchk += 1
                if n >= 100:
                    got0 = run(img, calc, calc_end, {UC_ARM64_REG_X19: e}, T[:101])
                    ok(got0 == 100, f'{game} retail CalcLevel should stop at 100, got {got0}')
        for n in range(0, 256):
            got = run(pat, gme, gme + 0x4C, {UC_ARM64_REG_X1: n}, T)
            ok(got == T[n], f'{game} GetMinExp({n})'); nchk += 1
    res.setdefault('unicorn_checks', {})[game] = nchk
res['retail_script_oddities_kept'] = sorted(res.get('retail_script_oddities_kept', set()))
res['fail_count'] = len(res['fail']); res['fail'] = res['fail'][:30]
print(json.dumps(res, indent=1))
