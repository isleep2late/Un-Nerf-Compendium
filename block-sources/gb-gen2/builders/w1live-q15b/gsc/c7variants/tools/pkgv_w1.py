#!/usr/bin/env python3
"""Package the D2-gen2 blocks: add-on IPS per block over the base Un-Nerf build,
trailer patches per block mix, all-blocks patches from the clean dump, proofs,
addons.json, caps-signatures.json, SHA1SUMS. Never overwrites: refuses an existing out dir."""
import hashlib, itertools, json, os, shutil, subprocess, sys, tempfile
sys.path.insert(0, '/home/gyarados/AI/is2l-cloud/v103/hack-unnerf/tools')
import romio, bps
C7 = sys.argv[1]                      # w1live/gsc/c7variants/<variant>  (lane W1 copy of E3's pkgv.py: LIVE / POOL)
VAR = os.path.basename(C7.rstrip('/'))
Q4 = f'/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gsc/q4/{VAR}'
OUT = f'{C7}/out'
assert not os.path.exists(OUT), 'refusing to overwrite ' + OUT
R = f'{C7}/roms'
CLEAN = '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/oak/en-rby/b16/base'
NAMES = {'L': 'LEVEL255', 'R': 'REMATCH', 'F': 'FACILITY255', 'H': 'FACILITYHACKMONS', 'r': 'REMATCH_POOL', 'h': 'FACILITYHACKMONS_POOL'}
REQ = {'L': [], 'R': [], 'F': ['LEVEL255'], 'H': [], 'r': [], 'h': []}
CONFL = {'R': ['REMATCH_POOL'], 'r': ['REMATCH'], 'H': ['FACILITYHACKMONS_POOL'], 'h': ['FACILITYHACKMONS']}
ORDER = 'LRrFHh'
def bdir(cfg):
    up = ''.join(c.upper() for c in ORDER if c in cfg).replace('RR', 'R').replace('HH', 'H')
    return up + ('P' if any(c.islower() for c in cfg) else '')
def compatible(combo):
    return not ('R' in combo and 'r' in combo) and not ('H' in combo and 'h' in combo)
GAMES = [
    dict(name='Crystal', rom='pokecrystal.gbc', tree='pokecrystal', title='Pokemon Crystal (USA, Europe)', rev='1.0',
         clean='pokecrystal.gbc', blocks='LRrFHh', full='LRFH', fullpool='LrFh', builds=['L', 'R', 'F', 'H', 'r', 'h', 'LR', 'RF', 'FH', 'Lr', 'rF', 'Fh', 'LRFH', 'LrFh']),
    dict(name='Crystal11', rom='pokecrystal11.gbc', tree='pokecrystal', title='Pokemon Crystal (USA, Europe)', rev='1.1',
         clean='pokecrystal11.gbc', blocks='LRrFHh', full='LRFH', fullpool='LrFh', builds=['L', 'R', 'F', 'H', 'r', 'h', 'LR', 'RF', 'FH', 'Lr', 'rF', 'Fh', 'LRFH', 'LrFh']),
    dict(name='Gold', rom='pokegold.gbc', tree='pokegold', title='Pokemon Gold (USA, Europe)', rev='1.0',
         clean='pokegold.gbc', blocks='LRr', full='LR', fullpool='Lr', builds=['L', 'R', 'r', 'LR', 'Lr']),
    dict(name='Silver', rom='pokesilver.gbc', tree='pokegold', title='Pokemon Silver (USA, Europe)', rev='1.0',
         clean='pokesilver.gbc', blocks='LRr', full='LR', fullpool='Lr', builds=['L', 'R', 'r', 'LR', 'Lr']),
]
sha = lambda b: hashlib.sha1(b).hexdigest()
rd = lambda p: open(p, 'rb').read()

def syms(path):
    d = {}
    for line in open(path):
        t = line.split()
        if len(t) == 2 and ':' in t[0] and not line.startswith(';'):
            b, a = t[0].split(':')
            d[t[1]] = int(b, 16) * 0x4000 + (int(a, 16) - (0x4000 if int(b, 16) else 0))
    return d

def trailer_region(g):
    s = syms(f'{R}/n/{g["rom"].replace(".gbc", ".sym")}')
    # the Stadium 2 checksum section is the last section of bank $7F (tools/stadium)
    start = 0x1FFDE0 if g['tree'] == 'pokecrystal' else 0x1FFDF8
    return [(0x14E, 2), (start, 0x200000 - start)]

def in_trailer(o, tr):
    return any(a <= o < a + n for a, n in tr)

def stadium(g, data):
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, 'x.gbc')
        open(p, 'wb').write(data)
        subprocess.run([f'{C7}/{g["tree"]}/tools/stadium', p], check=True)
        return rd(p)

def ips_from(records):
    return romio.ips_encode(records)

def addon_records(base, x, tr):
    recs, cur = [], None
    for o in range(len(base)):
        if base[o] != x[o] and not in_trailer(o, tr):
            if cur and o == cur[0] + len(cur[1]) and len(cur[1]) < 0xFFFF:
                cur[1].append(x[o])
            else:
                cur = [o, bytearray([x[o]])]; recs.append(cur)
    return [(o, bytes(b)) for o, b in recs]

def apply(data, patch):
    return bytes(romio.ips_apply(data, patch))

os.makedirs(OUT)
log, allsums, sigrows = [], [], []
old = json.load(open('/home/gyarados/AI/is2l-cloud/unc-gbjp/work/caps-c1/caps-signatures.json'))
summary = {}
for g in GAMES:
    base = rd(f'{R}/n/{g["rom"]}')
    q4rom = rd(f'{Q4}/{g["tree"]}/{g["rom"]}')
    assert sha(base) == sha(q4rom), (VAR, g['name'], 'blocks-off build differs from the q4 variant')
    log.append(f'{g["name"]}: every block off = q4/{VAR} build {sha(base)} MATCH')
    sn = syms(f'{R}/n/{g["rom"]}'.replace('.gbc', '.sym'))
    # The Gold/Silver post-game variants float their ROM0 map-entry hook into $0063, which LEVEL255's home code
    # owns; with LEVEL255 in, the linker puts the hook elsewhere in ROM0. That one move belongs to the LEVEL255 add-on.
    ALLOWED_L = {'UnNerfMapEntryHook'}
    for cfg in g['builds']:
        sa = syms(f'{R}/{bdir(cfg)}/{g["rom"]}'.replace('.gbc', '.sym'))
        moved = sorted(k for k in sn if k in sa and sn[k] != sa[k])
        assert not moved or ('L' in cfg and set(moved) <= ALLOWED_L), (VAR, g['name'], cfg, moved[:5])
        log.append(f'{g["name"]} {cfg}: {len(sn)} symbols of the blocks-off build, moved: {", ".join(f"{k} {sn[k]:06X}->{sa[k]:06X}" for k in moved) or "none"}')
    tr = trailer_region(g)
    gd = f'{OUT}/addons/{g["name"]}'
    os.makedirs(f'{gd}/trailer')
    single = {k: rd(f'{R}/{bdir(k)}/{g["rom"]}') for k in g['blocks']}
    addons, recsets, entries = {}, {}, []
    for k in g['blocks']:
        recs = addon_records(base, single[k], tr)
        recsets[k] = set(o + i for o, b in recs for i in range(len(b)))
        p = ips_from(recs)
        fn = f'{NAMES[k]}.ips'
        open(f'{gd}/{fn}', 'wb').write(p)
        addons[k] = p
        entries.append(dict(block=NAMES[k], file=f'{fn}', sha1=sha(p), bytes_changed=len(recsets[k]),
                            requires=REQ[k], conflicts=CONFL.get(k, []), default=k not in 'rh',
                            note={'L': 'round 6 LEVEL255 block, re-cut as an add-on over the base Un-Nerf build',
                                  'R': 'post-Champion Gym Leader / Elite Four / Champion / Red rematches',
                                  'F': 'Battle Tower opponents and the player auto-level at 255 (acts only when LEVEL255 is in)',
                                  'H': 'LIVE (default): each Battle Tower trainer\'s three sets are generated in the game (rematch/livegen) when the trainer is loaded',
                                  'r': 'POOL: as REMATCH, teams picked from the baked round 7 tables (plus the level-255 party fix)',
                                  'R': 'LIVE (default): post-Champion Gym Leader / Elite Four / Champion / Red rematches; each team is generated in the game at battle start (rematch/livegen)',
                                  'h': 'POOL: Battle Tower opponents from the baked 300-set hackmons pool (round 7)'}[k]))
    for a, b in itertools.combinations(g['blocks'], 2):
        if not compatible(a + b):
            continue
        ov = recsets[a] & recsets[b]
        assert not ov, (g['name'], a, b, sorted(ov)[:5])
    log.append(f'{g["name"]}: add-ons {", ".join(NAMES[k] for k in g["blocks"])} touch disjoint bytes (outside the derived trailer)')
    # trailer patch for every mix
    trailers = {}
    for n in range(len(g['blocks']) + 1):
        for combo in itertools.combinations(g['blocks'], n):
            if not compatible(combo):
                continue
            d = base
            for k in combo:
                d = apply(d, addons[k])
            fixed = stadium(g, d)
            recs = [(a, fixed[a:a + ln]) for a, ln in tr]
            tag = ''.join(combo) or 'none'
            name = '+'.join(NAMES[k] for k in combo) or 'none'
            p = ips_from(recs)
            open(f'{gd}/trailer/{name}.ips', 'wb').write(p)
            trailers[tag] = (name, p, fixed)
    # proofs against source builds, in forward and reverse order
    proofs = []
    for cfg in g['builds']:
        src = rd(f'{R}/{bdir(cfg)}/{g["rom"]}')
        res = []
        for order in (list(cfg), list(reversed(cfg))):
            d = base
            for k in order:
                d = apply(d, addons[k])
            d = apply(d, trailers[cfg][1])
            res.append(sha(d))
        ok = res[0] == res[1] == sha(src) == sha(trailers[cfg][2])
        proofs.append(dict(blocks=[NAMES[k] for k in cfg], source_build_sha1=sha(src), applied_sha1=res[0],
                           applied_reverse_sha1=res[1], match=ok))
        log.append(f'{g["name"]} {"+".join(NAMES[k] for k in cfg)}: source {sha(src)} applied {res[0]} reverse {res[1]} {"MATCH" if ok else "MISMATCH"}')
        assert ok
    # all-blocks patch from the clean dump, and the base check
    clean = rd(f'{CLEAN}/{g["clean"]}')
    full = rd(f'{R}/{bdir(g["full"])}/{g["rom"]}')
    fd = f'{OUT}/allblocks'
    os.makedirs(fd, exist_ok=True)
    ips, bp = romio.ips_make(clean, full), romio.bps_make(clean, full)
    open(f'{fd}/{g["name"]}_UnNerf_Postgame_q4_{VAR}_allblocks.ips', 'wb').write(ips)
    open(f'{fd}/{g["name"]}_UnNerf_Postgame_q4_{VAR}_allblocks.bps', 'wb').write(bp)
    r1 = sha(apply(clean, ips))
    r2 = bps.apply(clean, bp); r2 = sha(bytes(r2[0] if isinstance(r2, tuple) else r2))
    assert r1 == r2 == sha(full)
    log.append(f'{g["name"]} all blocks from clean {sha(clean)}: IPS and BPS re-applied -> {sha(full)} MATCH')
    meta = dict(game=g['title'], revision=g['rev'], rom=g['name'], variant=VAR, base_build=f'postgame/gsc/q4/{VAR} (Un-Nerf post-game q4, variant {VAR})', allblocks_is='LIVE (default): ' + '+'.join(NAMES[k] for k in g['full']),
                allblocks_pool_sha1=sha(rd(f'{R}/{bdir(g["fullpool"])}/{g["rom"]}')),
                base_build_sha1=sha(base), clean_sha1=sha(clean), allblocks_sha1=sha(full),
                apply='Apply any mix of the add-ons below to the base build, in any order, then the trailer patch named after that mix '
                      '(trailer/<BLOCK+BLOCK>.ips, blocks in the order LEVEL255, REMATCH, REMATCH_POOL, FACILITY255, FACILITYHACKMONS, FACILITYHACKMONS_POOL). '
                      'REMATCH and FACILITYHACKMONS are LIVE (default, generated in the game); their _POOL add-ons are the baked-table form; take one of each pair. '
                      'The trailer is the header global checksum and the Stadium 2 checksum area, which every block changes; '
                      'it is derived data (tools/stadium) and is shipped per mix as the combined add-on.',
                not_applicable=['EVTOTAL: Generations 1-2 use Stat Experience; there is no 510 total'] +
                               ([] if 'F' in g['blocks'] else ['FACILITY255, FACILITYHACKMONS: Gold and Silver have no battle facility (the Battle Tower is new in Crystal)']),
                addons=entries,
                trailers=[dict(mix=v[0], file=f'trailer/{v[0]}.ips', sha1=sha(v[1])) for v in trailers.values()],
                proofs=proofs)
    json.dump(meta, open(f'{gd}/addons.json', 'w'), indent=1)
    summary[g['name']] = meta
    # signature rows for the three new blocks
    SY = {'live': syms(f'{R}/{bdir(g["full"])}/{g["rom"]}'.replace('.gbc', '.sym')),
          'pool': syms(f'{R}/{bdir(g["fullpool"])}/{g["rom"]}'.replace('.gbc', '.sym'))}
    def row(block, label, where, n=16, variant='LIVE and POOL'):
        s = SY['pool' if variant == 'POOL' else 'live']
        o = s[label]
        x = single[{'LEVEL255': 'L', 'REMATCH': 'r' if variant == 'POOL' else 'R', 'FACILITY255': 'F', 'FACILITYHACKMONS': 'h' if variant == 'POOL' else 'H'}[block]]
        bank, addr = o // 0x4000, o % 0x4000 + (0x4000 if o >= 0x4000 else 0)
        sigrows.append(dict(game=g['title'], revision=g['rev'], block=block, livegen=variant,
                            where=f'ROM {bank:02X}:{addr:04X} ({where}); running memory bank {bank:02X} address ${addr:04X}',
                            offset=f'0x{o:06X}', retail_hex=base[o:o + n].hex(), patched_hex=x[o:o + n].hex()))
    lv = single['L']
    for o_ in old:
        if o_['block'] == 'LEVEL255' and o_['game'] == g['title'] and o_['revision'] == g['rev']:
            o = int(o_['offset'], 16); n = len(bytes.fromhex(o_['patched_hex']))
            assert lv[o:o + n].hex() == o_['patched_hex'], (VAR, o_)
            r_ = dict(o_)
            if base[o:o + n].hex() != o_['retail_hex']:
                r_['retail_hex'] = base[o:o + n].hex()
                r_['what'] = (o_.get('what', '') + ' (E3: on this post-game variant the bytes here without LEVEL255 are the '
                              'Un-Nerf map-entry hook, not zeros; detection by patched_hex is unchanged)').strip()
            sigrows.append(r_)
    log.append(f'{g["name"]}: round 6 LEVEL255 signature rows hold on this variant')
    row('REMATCH', 'ReadTrainerParty', 'ReadTrainerParty first instruction: call UNCRematchReadPartyStub', 3)
    row('REMATCH', 'UNCRematchLadder', 'UNCRematchLadder, bank $75 (the level ladder table)', 6)
    row('REMATCH', 'UNCRematch_LiveBuffer', 'UNCRematch_LiveBuffer, bank $75 (LIVE: request and generator call)', 16, 'LIVE')
    row('REMATCH', 'UNCRematchTeams', 'UNCRematchTeams, bank $75 (POOL: baked teams, first 16 bytes)', 16, 'POOL')
    if 'F' in g['blocks']:
        row('FACILITY255', 'UNCF255PlayerStub', 'UNCF255PlayerStub, Battle Tower auto-level hook stub')
        row('FACILITY255', 'UNCF255_Present', 'UNCF255_Present, bank $76 block code')
        row('FACILITYHACKMONS', 'UNCBTHStub', 'UNCBTHStub, Battle Tower opponent loader hook stub', 7)
        row('FACILITYHACKMONS', 'UNCBTHPool', 'UNCBTHPool, bank $7A hackmons pool (first 16 bytes)', 16, 'POOL')
        row('FACILITYHACKMONS', 'UNCBTH_LiveLoadMons', 'UNCBTH_LiveLoadMons, bank $7A (LIVE: request and generator call)', 16, 'LIVE')
for r_ in sigrows: r_['variant'] = VAR
json.dump(sigrows, open(f'{OUT}/caps-signatures.json', 'w'), indent=1)
open(f'{OUT}/proof.log', 'w').write('\n'.join(log) + '\n')
for root, _, files in os.walk(OUT):
    for f in sorted(files):
        p = os.path.join(root, f)
        if f != 'SHA1SUMS':
            allsums.append(f'{sha(rd(p))}  {os.path.relpath(p, OUT)}')
open(f'{OUT}/SHA1SUMS', 'w').write('\n'.join(sorted(allsums, key=lambda l: l.split('  ')[1])) + '\n')
print('\n'.join(log)); print(len(sigrows), 'new signature rows')
