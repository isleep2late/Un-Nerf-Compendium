import os, sys, json, zlib, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
import importlib.util as _iu
_sp = _iu.spec_from_file_location('swsh_unify', os.path.join(os.path.dirname(HERE), 'swsh-unify', 'unify.py'))
SU = _iu.module_from_spec(_sp)
sys.modules['swsh_unify'] = SU
_sp.loader.exec_module(SU)
sys.path.insert(0, HERE)
import fbr, trig, za_data as ZD

TID = '0100F43008C44000'
BID = '7222E13ECF6ADB3249B5DD5C57FA40B102245FCE'
VER = '1.0.1'
EXEFS_BLOCKS = ['LEVEL255', 'EVTOTAL']
ROMFS_BLOCKS = ['REMATCH', 'FACILITY255', 'FACILITYHACKMONS', 'PCEVENTS']
ALL_BLOCKS = EXEFS_BLOCKS + ROMFS_BLOCKS
TITLES = {'LEVEL255': 'Level255', 'EVTOTAL': 'EvTotal'}
REQUIRES = {'FACILITY255': ['LEVEL255'], 'REMATCH': ['LEVEL255']}
WA9 = os.path.join(SU.REPO, 'PKHaX', 'PKHeX.Core', 'Resources', 'legality', 'mgdb', 'wa9.pkl')


def inner(clean, target):
    return open(os.path.join(clean, target[len('romfs/'):]), 'rb').read()


def flag_names(b):
    r = trig.R(b)
    return [r.string(e, 0) for e in r.vec(r.u32(0), 0)]


def romfs_files(clean, blocks):
    files, owner, notes = {}, {}, {}
    tb = [b for b in ('REMATCH', 'FACILITY255', 'FACILITYHACKMONS') if b in blocks]
    if tb:
        sc = fbr.Schema(inner(clean, ZD.P_TRD[:-4] + '.bfbs'))
        src = inner(clean, ZD.P_TRD)
        tr = sc.decode(src)
        new, note = ZD.edit_trainers(tr, blocks)
        assert new != tr
        out = fbr.prepend(sc, src, new)
        files[ZD.P_TRD] = out
        owner[ZD.P_TRD] = tb
        notes['trainers'] = note
    if 'PCEVENTS' in blocks:
        cs = ZD.cards(open(WA9, 'rb').read())
        sc = fbr.Schema(inner(clean, ZD.P_PKD[:-4] + '.bfbs'))
        src = inner(clean, ZD.P_PKD)
        pk = sc.decode(src)
        new = ZD.edit_pokedata(pk, cs)
        out = fbr.prepend(sc, src, new)
        files[ZD.P_PKD] = out
        owner[ZD.P_PKD] = ['PCEVENTS']
        src = inner(clean, ZD.P_TRG)
        trs = trig.parse(src, pos=True)
        assert trig.parse(trig.build(trig.strip(trs))) == trig.strip(trs)
        new, note = ZD.edit_triggers(trs, cs, flag_names(inner(clean, ZD.P_FLG)))
        out = trig.prepend(src, new)
        files[ZD.P_TRG] = out
        owner[ZD.P_TRG] = ['PCEVENTS']
        notes['pcevents'] = note
    return files, owner, notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--extract', required=True)
    ap.add_argument('--clean')
    ap.add_argument('--trpfd')
    ap.add_argument('--out', required=True)
    ap.add_argument('--recipes')
    ap.add_argument('--tag', default='unify')
    ap.add_argument('blocks', nargs='+')
    a = ap.parse_args()
    import nso
    if os.path.exists(a.out):
        raise SystemExit('refusing an existing out folder')
    for b in a.blocks:
        assert b in ALL_BLOCKS, b
        for need in REQUIRES.get(b, []):
            if need not in a.blocks:
                raise SystemExit(f'{b} needs {need}')
    sections = []
    for b in a.blocks:
        if b not in EXEFS_BLOCKS:
            continue
        p = SU.find_one(os.path.join(SU.REPO, 'addons', 'legends-z-a-1-0-0-1-0-1', 'layers', 'za', b, 'emulator'), '.pchtxt')
        bid, rows = SU.read_pchtxt(open(p).read())
        assert bid == BID
        sections.append((b, rows))
    n = SU.check_overlap(sections)
    img, segs, bidraw = nso.load(os.path.join(a.extract, 'exefs', 'main'))
    assert bidraw[:20].hex().upper() == BID
    rows = [r for _, rs in sections for r in rs]
    pimg = bytearray(img)
    for x, d in rows:
        pimg[x:x + len(d)] = d
    root = os.path.join(a.out, TID)
    os.makedirs(os.path.join(root, 'exefs'))
    os.makedirs(os.path.join(root, 'ips'))
    t = [f'@nsobid-{BID}', '@flag offset_shift 0x100', '']
    for k, r in sections:
        t += [TITLES[k], '@enabled'] + [f'{x:08X} {d.hex().upper()}' for x, d in r] + ['']
    pch = ('\n'.join(t + ['@stop']) + '\n').encode()
    open(os.path.join(root, 'exefs', 'is2l-unc.pchtxt'), 'wb').write(pch)
    ip = SU.ips32(rows)
    open(os.path.join(root, 'ips', f'{BID}.ips'), 'wb').write(ip)
    man = {'game': 'legends-z-a', 'title_id': TID, 'build_id': BID, 'blocks': a.blocks,
           'main': {'clean_sha1': SU.sha1(bytes(img)), 'result_sha1': SU.sha1(bytes(pimg)), 'rows': n},
           'sections': [{'title': TITLES[k], 'block': k, 'rows': len(r), 'bytes': sum(len(d) for _, d in r)} for k, r in sections],
           'exefs': {'is2l-unc.pchtxt': {'sha1': SU.sha1(pch), 'sha256': SU.sha256(pch), 'size': len(pch)}},
           'ips': {'name': f'{BID}.ips', 'sha1': SU.sha1(ip), 'sha256': SU.sha256(ip), 'size': len(ip)}, 'romfs': {}}
    if set(a.blocks) & set(ROMFS_BLOCKS):
        if not a.clean:
            raise SystemExit('romfs blocks need --clean (inner files from nxtool trpfs-extract)')
        tools = os.environ.get('IS2L_UNNERF_TOOLS', '/home/gyarados/AI/is2l-cloud/v105-memcheck/isleep2late-Files/tools/unnerf')
        sys.path.insert(0, tools)
        import trinityfd as T
        import deltalib as D
        files, owner, notes = romfs_files(a.clean, a.blocks)
        man['notes'] = notes
        rec, deltas = {}, []
        pre = f'atmosphere/contents/{TID}/'
        for target in sorted(files):
            data = files[target]
            src = inner(a.clean, target)
            p = D.bps_encode(src, data)
            assert SU.bps_apply(p, src) == data
            rel = target + '.bps'
            op = os.path.join(root, rel)
            os.makedirs(os.path.dirname(op), exist_ok=True)
            open(op, 'wb').write(p)
            man['romfs'][target] = {'blocks': owner[target], 'kind': 'bps', 'container': T.TRPFS, 'path': rel,
                                    'source_sha1': SU.sha1(src), 'source_size': len(src), 'source_crc32': '%08x' % zlib.crc32(src),
                                    'patch_sha1': SU.sha1(p), 'result_sha1': SU.sha1(data), 'result_sha256': SU.sha256(data), 'result_size': len(data)}
            rec[pre + 'is2l-delta/' + rel] = p
            deltas.append({'container': T.TRPFS, 'patch': 'is2l-delta/' + rel, 'result_sha1': SU.sha1(data), 'result_sha256': SU.sha256(data),
                           'source_crc32': '%08x' % zlib.crc32(src), 'source_sha1': SU.sha1(src), 'source_size': len(src), 'target': target})
        fd_src = open(a.trpfd or os.path.join(a.extract, 'romfs-base', 'arc', 'data.trpfd'), 'rb').read()
        names = sorted(T.inner_path(x) for x in files)
        fd = T.loose(fd_src, [T.fnv(x) for x in names])
        rule = T.rule_json([T.fnv(x) for x in names], {'crc32': '%08x' % zlib.crc32(fd_src), 'sha1': SU.sha1(fd_src), 'size': len(fd_src)},
                           {'sha1': SU.sha1(fd), 'sha256': SU.sha256(fd), 'size': len(fd)}, names=names)
        rb = (json.dumps(rule, indent=1, sort_keys=True) + '\n').encode()
        rel = T.TRPFD + '.loose.json'
        os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
        open(os.path.join(root, rel), 'wb').write(rb)
        man['romfs'][T.TRPFD] = {'blocks': sorted({b for x in files for b in owner[x]}), 'kind': 'trpfd-loose', 'path': rel,
                                 'source_sha1': SU.sha1(fd_src), 'source_size': len(fd_src), 'source_crc32': '%08x' % zlib.crc32(fd_src),
                                 'result_sha1': SU.sha1(fd), 'result_sha256': SU.sha256(fd), 'result_size': len(fd), 'loose': names}
        rec[pre + 'is2l-delta/' + rel] = rb
        deltas.append({'container': None, 'patch': 'is2l-delta/' + rel, 'result_sha1': SU.sha1(fd), 'result_sha256': SU.sha256(fd), 'rule': T.RULE,
                       'source_crc32': '%08x' % zlib.crc32(fd_src), 'source_sha1': SU.sha1(fd_src), 'source_size': len(fd_src), 'target': T.TRPFD})
        rec[pre + 'is2l-delta/deltas.json'] = (json.dumps({'schema': 2, 'deltas': sorted(deltas, key=lambda r: r['target'])}, indent=1, sort_keys=True) + '\n').encode()
        if a.recipes:
            os.makedirs(a.recipes, exist_ok=True)
            zb = SU.zip_bytes(rec)
            zn = f'is2l-legends-z-a-{VER}-{a.tag}.recipe.zip'
            open(os.path.join(a.recipes, zn), 'wb').write(zb)
            man['recipe'] = {'name': zn, 'sha1': SU.sha1(zb), 'sha256': SU.sha256(zb), 'size': len(zb)}
        built = os.path.join(a.out, 'built-romfs')
        for target, data in list(files.items()) + [(T.TRPFD, fd)]:
            op = os.path.join(built, target)
            os.makedirs(os.path.dirname(op), exist_ok=True)
            open(op, 'wb').write(data)
    json.dump(man, open(os.path.join(root, 'MANIFEST.json'), 'w'), indent=1, sort_keys=True)
    open(os.path.join(root, 'MANIFEST.json'), 'a').write('\n')
    print('za main', man['main'], 'pchtxt', man['exefs']['is2l-unc.pchtxt']['sha1'], 'ips', man['ips']['sha1'])
    for k, v in sorted(man['romfs'].items()):
        print('za romfs', k, v['blocks'], v['result_sha1'])


if __name__ == '__main__':
    main()
