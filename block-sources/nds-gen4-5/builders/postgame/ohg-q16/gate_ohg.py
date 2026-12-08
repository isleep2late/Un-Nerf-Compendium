#!/usr/bin/env python3
import hashlib, json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'blocks7-gen4', 'tools'))
import ohg_caps as O
import addons as A

RC8 = '/home/gyarados/AI/is2l-cloud/results-logs/v104/quant16/ohg/origin_hg_en_rc8.nds'
STEM = 'OHG403-EN-rc8_UnNerf'
OUT = os.path.join(HERE, 'out')
BUILDS = os.path.join(HERE, 'builds')
NA = [
    "REMATCH: the hack replaces the HeartGold battle overlay with its own engine and trainer data, so the HeartGold rematch builder has no sites to hook",
    "FACILITY255: the hack changed the Battle Frontier code; the HeartGold facility finders refuse it (frontier EV split 1 site, 3 expected)",
    "FACILITYHACKMONS: the same Battle Frontier change as FACILITY255",
]


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(BUILDS, exist_ok=True)
    if os.path.exists(os.path.join(OUT, 'addons.json')):
        raise SystemExit('%s exists; never overwrite an earlier build' % OUT)
    logf = open(os.path.join(HERE, 'gate.log'), 'w')

    def log(s):
        line = time.strftime('%H:%M:%S ') + s
        print(line)
        logf.write(line + '\n')
        logf.flush()
    src = open(RC8, 'rb').read()
    if sha1(src) != O.RC8_SHA1:
        raise SystemExit('the rc8 ROM is not the expected file')
    base = src + b'\xff' * (O.padded_size(len(src)) - len(src))
    log('base %s padded with 0xFF to %d bytes (CRC-32 %08x)' % (O.RC8_SHA1, len(base), A.zlib.crc32(base) & 0xFFFFFFFF))
    sets = {'LEVEL255': ['LEVEL255'], 'EVTOTAL': ['EVTOTAL'], 'LEVEL255+EVTOTAL': ['LEVEL255', 'EVTOTAL']}
    built, plans = {}, {}
    for key, blocks in sets.items():
        out, plan, info = O.build(src, blocks, os.path.join(HERE, 'build'))
        built[key], plans[key] = out, plan
        name = '%s.%s.nds' % (STEM, key.lower().replace('+', '-'))
        open(os.path.join(BUILDS, name), 'wb').write(out)
        log('build %s: %d edits %s sha1 %s' % (key, len(plan), info, sha1(out)))
    try:
        O.build(built['LEVEL255+EVTOTAL'], O.BLOCKS, os.path.join(HERE, 'build'))
        raise SystemExit('second pass was not refused')
    except SystemExit as e:
        if 'not refused' in str(e):
            raise
        log('second pass refused: %s' % e)
    addons = []
    patches = {}
    for blk in ('LEVEL255', 'EVTOTAL'):
        runs = A.diff_runs(base, built[blk])
        patch, target = A.bps_positional(base, runs)
        if target != built[blk]:
            raise SystemExit('%s: positional patch does not rebuild the build' % blk)
        fn = '%s.addon-%s.bps' % (STEM, blk.lower())
        open(os.path.join(OUT, fn), 'wb').write(patch)
        patches[blk] = patch
        ours = sum(len(d) for s, d in runs)
        log('add-on %s: %s, %d runs, %d bytes written, sha1 %s' % (blk, fn, len(runs), ours, sha1(patch)))
        addons.append({"block": blk, "file": fn, "sha1": sha1(patch), "requires": [], "conflicts": [], "note": "",
                       "bytes_written": ours, "result_sha1": sha1(built[blk])})
    proofs = []

    def prove(kind, order, want_key):
        rom = bytearray(base)
        for i, blk in enumerate(order):
            A.apply_addon(rom, patches[blk], strict=(len(order) == 1))
        ok = bytes(rom) == built[want_key]
        proofs.append({"kind": kind, "addons": order, "applied_on": "base", "same_as_build": ok, "build_sha1": sha1(built[want_key])})
        log('proof %s %s: %s' % (kind, '+'.join(order), 'PASS' if ok else 'FAIL'))
        if not ok:
            raise SystemExit('proof failed')
    prove('single', ['LEVEL255'], 'LEVEL255')
    prove('single', ['EVTOTAL'], 'EVTOTAL')
    prove('pair', ['LEVEL255', 'EVTOTAL'], 'LEVEL255+EVTOTAL')
    prove('pair', ['EVTOTAL', 'LEVEL255'], 'LEVEL255+EVTOTAL')
    rows = O.signature_rows(src, plans['LEVEL255+EVTOTAL'])
    json.dump(rows, open(os.path.join(OUT, 'caps-signatures.json'), 'w'), indent=1)
    doc = {"game": O.NAME, "hack": O.HACK, "revision": O.REVISION, "platform": "nds",
           "base_build": RC8, "base_build_sha1": O.RC8_SHA1,
           "base_padded_size": len(base), "base_padded_crc32": "%08x" % (A.zlib.crc32(base) & 0xFFFFFFFF),
           "full_build": '%s.level255-evtotal.nds (in ../builds, never published)' % STEM, "full_build_sha1": sha1(built['LEVEL255+EVTOTAL']),
           "apply_rule": "positional BPS over the rc8 ROM padded with 0xFF to base_padded_size; stack in any order; skip source/target CRC when stacking",
           "addons": addons, "proofs": proofs,
           "builds": {k: sha1(v) for k, v in built.items()},
           "not_applicable": NA}
    json.dump(doc, open(os.path.join(OUT, 'addons.json'), 'w'), indent=1)
    sums = []
    for fn in sorted(os.listdir(OUT)):
        if fn.endswith('.bps') or fn.endswith('.json'):
            sums.append('%s  %s' % (sha1(open(os.path.join(OUT, fn), 'rb').read()), fn))
    open(os.path.join(OUT, 'SHA1SUMS'), 'w').write('\n'.join(sums) + '\n')
    log('done: %d signature rows' % len(rows))


if __name__ == '__main__':
    main()
