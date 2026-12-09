import os, sys, json, struct, zipfile, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import unify as U
SU = U.SU
FAILS = []


def check(msg, ok):
    print(('ok   ' if ok else 'FAIL ') + msg)
    if not ok:
        FAILS.append(msg)


def main():
    import nso
    ap = argparse.ArgumentParser()
    ap.add_argument('--extract', required=True)
    ap.add_argument('--root', required=True)
    ap.add_argument('--recipes', required=True)
    a = ap.parse_args()
    gr = os.path.join(a.root, U.TID)
    m = json.load(open(os.path.join(gr, 'MANIFEST.json')))
    clean = lambda t: open(os.path.join(a.extract, t), 'rb').read()
    for t, r in sorted(m['romfs'].items()):
        b = SU.bps_apply(open(os.path.join(gr, r['path']), 'rb').read(), clean(t))
        check(f'{t} ({"+".join(r["blocks"])}) re-applied to clean matches {r["result_sha1"][:12]}', SU.sha1(b) == r['result_sha1'])
    z = zipfile.ZipFile(os.path.join(a.recipes, m['recipe']['name']))
    pre = f'atmosphere/contents/{U.TID}/'
    rows = json.loads(z.read(pre + 'is2l-delta/deltas.json'))['deltas']
    check(f'recipe rebuilds all {len(rows)} romfs files from clean', len(rows) == len(m['romfs']) and all(
        SU.sha1(SU.bps_apply(z.read(pre + r['patch']), clean(r['target']))) == r['result_sha1'] for r in rows))
    check('RankFilter is not in the recipe', all(r['target'] != U.P_RC for r in rows))
    o = m['optional']['RankFilter']
    src = clean(o['target'])
    b = SU.bps_apply(open(os.path.join(gr, o['path']), 'rb').read(), src)
    diff = [i for i in range(len(src)) if src[i] != b[i]]
    check(f'RankFilter (disabled) re-applies to clean, one byte changed at {diff}, loadbool false -> true after the rank compare',
          SU.sha1(b) == o['result_sha1'] and len(b) == len(src) and diff == [o['instruction_offset'] + 2] and o['enabled'] is False)
    b3 = zipfile.ZipFile(os.path.join(U.REPO, 'switch-recipes', 'b3-20261202', 'is2l-legends-arceus-1.1.1-b3-20261202.recipe.zip'))
    for r in json.loads(b3.read(pre + 'is2l-delta/deltas.json'))['deltas']:
        if r['target'] in (U.P_SUB199, U.P_BODY) and 'PCEVENTS' in m['blocks']:
            continue
        if r['target'] == U.P_PAK and 'RESPAWNPLUS' in m['blocks']:
            continue
        check(f'b3 file {r["target"]} unchanged in the default', m['romfs'][r['target']]['result_sha1'] == r['result_sha1'])
    comb = os.path.join(U.layer('COMBINED-LEVEL255+FACILITY255+FACILITYHACKMONS'), 'atmosphere', 'contents', U.TID, U.P_EE + '.bps')
    check('poke_event_encount.bin equals the COMBINED-LEVEL255+FACILITY255+FACILITYHACKMONS add-on',
          SU.sha1(SU.bps_apply(open(comb, 'rb').read(), clean(U.P_EE))) == m['romfs'][U.P_EE]['result_sha1'])
    text = open(os.path.join(gr, 'exefs', 'is2l-unc.pchtxt')).read()
    secs, cur, prev = [], None, None
    for line in text.splitlines():
        s = line.strip()
        if s == '@enabled':
            cur = (prev, []); secs.append(cur)
        elif s.startswith('@') or len(s) < 11:
            cur = None
        elif cur is not None:
            x, h = s.split(None, 1); cur[1].append((int(x, 16), bytes.fromhex(h)))
        prev = s
    src = {'Level255': os.path.join(U.layer('LEVEL255'), 'emulator'), 'Effort': os.path.join(U.layer('EFFORT'), 'emulator'),
           'LiveCore': os.path.join(U.layer('FACILITYHACKMONS'), 'emulator', U.TID, 'is2l-unc-livegen'),
           'LiveHook': os.path.join(U.layer('FACILITYHACKMONS'), 'emulator', U.TID, 'is2l-unc-live')}
    for ti, rs in secs:
        check(f'section {ti} ({len(ti)} chars) rows equal its add-on pchtxt', len(ti) < 11 and SU.read_pchtxt(open(SU.find_one(src[ti], '.pchtxt')).read())[1] == rs)
    spans = sorted((x, x + len(d)) for _, rs in secs for x, d in rs)
    check(f'no overlapping rows ({len(spans)})', all(q[0] >= p[1] for p, q in zip(spans, spans[1:])))
    img, _, _ = nso.load(os.path.join(a.extract, 'exefs', 'main'))
    p = bytearray(img)
    for _, rs in secs:
        for x, d in rs:
            p[x:x + len(d)] = d
    check(f'pchtxt on clean main = {m["main"]["result_sha1"][:12]}', SU.sha1(bytes(p)) == m['main']['result_sha1'])
    q = bytearray(img); ip = open(os.path.join(gr, 'ips', U.BID + '.ips'), 'rb').read(); i = 5
    while ip[i:i + 4] != b'EEOF':
        o_, n = struct.unpack('>IH', ip[i:i + 6]); i += 6
        q[o_ - 0x100:o_ - 0x100 + n] = ip[i:i + n]; i += n
    check('IPS32 on clean main gives the same image', q == p)
    check('subsdk9 is the FACILITYHACKMONS LIVE module', open(os.path.join(gr, 'exefs', 'subsdk9'), 'rb').read() == open(
        os.path.join(U.layer('FACILITYHACKMONS'), 'atmosphere', 'contents', U.TID, 'exefs', 'subsdk9'), 'rb').read())
    if m.get('pcevents'):
        check(f'PCEVENTS: {len(m["pcevents"])} Pokemon cards and {len(m.get("pcevents_items", []))} item cards, poke_add/trigger/script written', all(m['romfs'][t]['blocks'][-1] == 'PCEVENTS' for t in (U.P_ADD, U.P_SUB199, U.P_BODY)))
    for t, r in sorted(m.get('trainers', {}).items()):
        f = f'romfs/bin/trainer/trdata_{t}.bin'
        check(f'{f} is a {r["block"]} file at Lv {r["level"]}', f in m['romfs'] and m['romfs'][f]['blocks'] == [r['block']] and r['level'] <= 255)
    print('FAILS', len(FAILS))
    sys.exit(1 if FAILS else 0)


if __name__ == '__main__':
    main()
