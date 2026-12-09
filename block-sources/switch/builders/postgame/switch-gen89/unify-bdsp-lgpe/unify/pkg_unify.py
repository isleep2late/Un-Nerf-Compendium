import sys, os, json, hashlib, struct, shutil, zlib
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(W, 'caps', 'tools'))
sys.path.insert(0, os.environ.get('UNNERF_TOOLS', '/home/gyarados/AI/is2l-cloud/v105-memcheck/isleep2late-Files/tools/unnerf'))
import nso
import deltalib as D

S89 = W
W5 = os.path.join(S89, 'w5-live-l2', 'out-20261203-l2b', 'recipe-REMATCH_LIVE-FACILITYHACKMONS_LIVE')
BDSP_LIVE = os.path.join(S89, 'bdsp-q8', '..', 'bdsp-q14-l2', 'out-20261203-l2-w5', 'all-blocks-recipe', 'LIVE')

GAMES = {
    'bd': dict(fam='bdsp', tid='0100000011D90000', bid='94CEAE325C205C4B9D6F7235552F28FD', dir='bdsp/BrilliantDiamond',
               ext=os.path.join(S89, 'bdsp-q8', 'extract', 'bd'), built=os.path.join(S89, 'out-bdsp-all', 'bd'), live=os.path.join(BDSP_LIVE, 'bd'),
               base=[('NoTowerClause', 'bdsp/BrilliantDiamond/exefs/noclause.pchtxt'), ('CatchEvery', 'bdsp/BrilliantDiamond/exefs/catchevery.pchtxt')],
               base_ips='bdsp/BrilliantDiamond/exefs/94CEAE325C205C4B9D6F7235552F28FD.ips', out='bdsp/BrilliantDiamond'),
    'sp': dict(fam='bdsp', tid='010018E011D92000', bid='38F59CBDA2EB9C44B72F94C4D25935A2', dir='bdsp/ShiningPearl',
               ext=os.path.join(S89, 'bdsp-q8', 'extract', 'sp'), built=os.path.join(S89, 'out-bdsp-all', 'sp'), live=os.path.join(BDSP_LIVE, 'sp'),
               base=[('NoTowerClause', 'bdsp/ShiningPearl/exefs/noclause.pchtxt'), ('CatchEvery', 'bdsp/ShiningPearl/exefs/catchevery.pchtxt')],
               base_ips='bdsp/ShiningPearl/exefs/38F59CBDA2EB9C44B72F94C4D25935A2.ips', out='bdsp/ShiningPearl'),
    'lgp': dict(fam='lgpe', tid='010003F003A34000', bid='C208DB6A4EF4361F28B8402BE0F7CD9A00000000',
                ext=os.path.join(S89, 'extract', 'lgp'), built=os.path.join(S89, 'out-lgpe-all', 'all-blocks', 'lgp'), live=os.path.join(W5, 'lgp'),
                base=[('CatchEvery', 'lgpe/LetsGoPikachu/010003F003A34000/CatchEvery/exefs/catchevery.pchtxt')],
                base_ips='lgpe/LetsGoPikachu/010003F003A34000/CatchEvery/exefs/C208DB6A4EF4361F28B8402BE0F7CD9A00000000.ips',
                out='lgpe/LetsGoPikachu/010003F003A34000/UNC'),
    'lge': dict(fam='lgpe', tid='0100187003A36000', bid='5831EC64D6B696FD69E69505821B97B100000000',
                ext=os.path.join(S89, 'extract', 'lge'), built=os.path.join(S89, 'out-lgpe-all', 'all-blocks', 'lge'), live=os.path.join(W5, 'lge'),
                base=[('CatchEvery', 'lgpe/LetsGoEevee/0100187003A36000/CatchEvery/exefs/catchevery.pchtxt')],
                base_ips='lgpe/LetsGoEevee/0100187003A36000/CatchEvery/exefs/5831EC64D6B696FD69E69505821B97B100000000.ips',
                out='lgpe/LetsGoEevee/0100187003A36000/UNC'),
}
SECTIONS = {
    'bdsp': [('LEVEL255', 'is2l-unc-level255', 'built'), ('EVTOTAL', 'is2l-unc-evtotal', 'built'),
             ('FACILITY255', 'is2l-unc-facility255', 'built'), ('FACILITYHACKMONS', 'is2l-unc-live-facility', 'live'),
             ('LIVE core', 'is2l-unc-livegen', 'live'), ('REMATCH', 'is2l-unc-rematch', 'built'),
             ('REMATCH LIVE', 'is2l-unc-live-rematch', 'live'), ('ROAMERS', 'is2l-unc-roamers', 'built'),
             ('PCEVENTS', 'is2l-unc-pcevents', 'built')],
    'lgpe': [('LEVEL255', 'is2l-unc-level255', 'built'), ('LIVE core', 'is2l-unc-livegen', 'live'),
             ('REMATCH', 'is2l-unc-rematch', 'live'), ('REMATCH LIVE', 'is2l-unc-live-rematch', 'live')],
}

def sha1(b): return hashlib.sha1(b).hexdigest()

def ips_rows(d):
    assert d[:5] == b'IPS32'; p = 5; out = []
    while d[p:p + 4] != b'EEOF':
        off = struct.unpack('>I', d[p:p + 4])[0]; n = struct.unpack('>H', d[p + 4:p + 6])[0]; p += 6
        if n == 0:
            rl = struct.unpack('>H', d[p:p + 2])[0]; out.append((off, d[p + 2:p + 3] * rl)); p += 3
        else:
            out.append((off, d[p:p + n])); p += n
    return out

def ips_write(rows):
    b = bytearray(b'IPS32')
    for off, data in sorted(rows):
        for i in range(0, len(data), 0xFFFF):
            c = data[i:i + 0xFFFF]
            b += struct.pack('>IH', off + i, len(c)) + c
    return bytes(b + b'EEOF')

def pch_rows(text):
    rows = []; on = False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith('@enabled'): on = True; continue
        if s.startswith('@stop'): break
        if not on or not s or s.startswith(('@', '#', '//')): continue
        a, v = s.split()[:2]
        rows.append((int(a, 16) + 0x100, bytes.fromhex(v)))
    return rows

def bmap(rows):
    m = {}
    for off, d in rows:
        for k in range(len(d)): m[off + k] = d[k]
    return m

def apply_rows(img, rows):
    img = bytearray(img)
    for off, d in rows:
        o = off - 0x100; assert o + len(d) <= len(img)
        img[o:o + len(d)] = d
    return bytes(img)

def bps(src, dst):
    p = D.bps_encode(src, dst)
    assert D.bps_apply(p, src) == dst
    return p

def pack_game(g, repo, report):
    c = GAMES[g]; bid = c['bid']; tid = c['tid']
    secs = []
    for name, rel in c['base']:
        secs.append((name, pch_rows(open(os.path.join(repo, rel)).read()), rel))
    base_ips_rows = sum([r for _, r, _ in secs], [])
    for name, folder, src in SECTIONS[c['fam']]:
        root = c[src]
        pt = os.path.join(root, 'emulator', tid, folder, 'exefs', bid + '.pchtxt')
        ip = os.path.join(root, 'atmosphere', 'exefs_patches', folder, bid + '.ips')
        pr = pch_rows(open(pt).read()); ir = ips_rows(open(ip, 'rb').read())
        assert bmap(pr) == bmap(ir), (g, name)
        secs.append((name, pr, folder))
    owner = {}; overlaps = []
    for name, rows, _ in secs:
        for off, d in rows:
            for k in range(len(d)):
                if off + k in owner: overlaps.append((name, owner[off + k], hex(off + k)))
                owner[off + k] = name
    assert bmap(sum([r for n, r, _ in secs if n in dict(c['base'])], [])) == bmap(base_ips_rows), g
    img, segs, _ = nso.load(os.path.join(c['ext'], 'exefs', 'main'))
    clean = bytes(img)
    merged = ips_write(sum([r for _, r, _ in secs], []))
    one = apply_rows(clean, ips_rows(merged))
    seq = clean
    seq = apply_rows(seq, base_ips_rows)
    for name, folder, src in SECTIONS[c['fam']]:
        seq = apply_rows(seq, ips_rows(open(os.path.join(c[src], 'atmosphere', 'exefs_patches', folder, bid + '.ips'), 'rb').read()))
    assert one == seq
    pch = f'@nsobid-{bid}\n@flag offset_shift 0x100\n\n@enabled\n'
    for name, rows, _ in secs:
        pch += f'// {name}\n' + ''.join(f'{off - 0x100:08X} {d.hex().upper()}\n' for off, d in rows)
    pch += '@stop\n'
    assert bmap(pch_rows(pch)) == bmap(ips_rows(merged))
    out = os.path.join(repo, c['out'])
    files = {}
    files['exefs/' + bid + '.ips'] = merged
    files['exefs/unc.pchtxt'] = pch.encode()
    sub = open(os.path.join(c['live'], 'atmosphere', 'contents', tid, 'exefs', 'subsdk9'), 'rb').read()
    assert sub == open(os.path.join(c['live'], 'emulator', tid, 'is2l-unc-livegen', 'exefs', 'subsdk9'), 'rb').read()
    files['exefs/subsdk9'] = sub
    rroot = os.path.join(c['built'], 'atmosphere', 'contents', tid, 'romfs')
    rom = []
    for r, _, fs in os.walk(rroot):
        for fn in fs:
            p = os.path.join(r, fn); rel = os.path.relpath(p, rroot); rom.append(rel)
    rom.sort(); romrows = []
    entries = []
    for rel in rom:
        dst = open(os.path.join(rroot, rel), 'rb').read()
        sp = os.path.join(c['ext'], 'romfs', rel)
        if os.path.exists(sp):
            src = open(sp, 'rb').read(); p = bps(src, dst)
            romrows.append(dict(target='romfs/' + rel, kind='bps', clean=sha1(src), result=sha1(dst)))
            entries.append(dict(target='romfs/' + rel, kind='bps', source=dict(size=len(src), sha1=sha1(src), crc32='%08x' % zlib.crc32(src)),
                                result=dict(sha1=sha1(dst), sha256=hashlib.sha256(dst).hexdigest(), size=len(dst)), data=p))
        else:
            romrows.append(dict(target='romfs/' + rel, kind='file', clean=None, result=sha1(dst)))
            entries.append(dict(target='romfs/' + rel, kind='file', result=dict(sha1=sha1(dst), sha256=hashlib.sha256(dst).hexdigest(), size=len(dst)), data=dst))
    if c['fam'] == 'bdsp':
        for e in entries:
            assert e['kind'] == 'bps'
            files[e['target'] + '.bps'] = e['data']
    else:
        files['romfs.is2lpack'] = D.pack_write([dict(e) for e in entries])
        for e, data in D.pack_read(files['romfs.is2lpack']):
            dst = open(os.path.join(rroot, e['target'][len('romfs/'):]), 'rb').read()
            if e['kind'] == 'bps':
                src = open(os.path.join(c['ext'], e['target']), 'rb').read()
                assert D.bps_apply(data, src) == dst
            else:
                assert data == dst
    for rel, b in files.items():
        p = os.path.join(out, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(b)
    report[g] = dict(out=c['out'], sections=[n for n, _, _ in secs], overlaps=overlaps, ips_rows=len(ips_rows(merged)),
                     clean_main=sha1(clean), result_main=sha1(one), romfs=len(romrows),
                     romfs_bps=sum(1 for r in romrows if r['kind'] == 'bps'), romfs_new=sum(1 for r in romrows if r['kind'] == 'file'),
                     files={rel: dict(sha1=sha1(b), size=len(b)) for rel, b in sorted(files.items())},
                     romfs_rows=romrows)
    return report[g]

if __name__ == '__main__':
    repo = sys.argv[1]; games = sys.argv[2:] or list(GAMES)
    rp = os.path.join(HERE, 'pkg-report.json')
    report = json.load(open(rp)) if os.path.exists(rp) else {}
    for g in games:
        r = pack_game(g, repo, report)
        print(g, 'sections', r['sections'], 'overlaps', len(r['overlaps']), 'rows', r['ips_rows'], 'clean', r['clean_main'], 'result', r['result_main'], 'romfs', r['romfs'], r['romfs_bps'], r['romfs_new'])
    json.dump(report, open(rp, 'w'), indent=1)
