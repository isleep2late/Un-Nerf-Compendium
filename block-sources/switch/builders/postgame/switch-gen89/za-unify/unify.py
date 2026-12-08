import os, sys, json, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
import importlib.util as _iu
_sp = _iu.spec_from_file_location('swsh_unify', os.path.join(os.path.dirname(HERE), 'swsh-unify', 'unify.py'))
SU = _iu.module_from_spec(_sp)
sys.modules['swsh_unify'] = SU
_sp.loader.exec_module(SU)

TID = '0100F43008C44000'
BID = '7222E13ECF6ADB3249B5DD5C57FA40B102245FCE'
ALL_BLOCKS = ['LEVEL255', 'EVTOTAL']
TITLES = {'LEVEL255': 'Level255', 'EVTOTAL': 'EvTotal'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--extract', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('blocks', nargs='+')
    a = ap.parse_args()
    import nso
    if os.path.exists(a.out):
        raise SystemExit('refusing an existing out folder')
    sections = []
    for b in a.blocks:
        assert b in ALL_BLOCKS, b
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
    json.dump(man, open(os.path.join(root, 'MANIFEST.json'), 'w'), indent=1, sort_keys=True)
    open(os.path.join(root, 'MANIFEST.json'), 'a').write('\n')
    print('za main', man['main'], 'pchtxt', man['exefs']['is2l-unc.pchtxt']['sha1'], 'ips', man['ips']['sha1'])


if __name__ == '__main__':
    main()
