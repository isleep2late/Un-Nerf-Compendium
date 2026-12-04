import os, sys, json, hashlib, shutil, subprocess, itertools
HERE = os.path.dirname(os.path.abspath(__file__))
Q = os.path.dirname(HERE)
W = os.path.dirname(Q)
sys.path.insert(0, os.path.join(Q, 'src'))
sys.path.insert(0, os.path.join(W, 'caps', 'tools'))
import mkrecipe, apply as capply
from games import GAMES
import swsh_blocks, sv_blocks, pla_blocks
PKG = os.path.join(W, 'package', 'b3-20261202')
PKGDIR = {'sword': 'sword', 'shield': 'shield', 'pla': 'legends-arceus', 'scarlet': 'scarlet', 'violet': 'violet'}
JSONG = {'sword': 'sword', 'shield': 'shield', 'scarlet': 'scarlet', 'violet': 'violet', 'pla': 'legendsarceus'}
FOLDER = {'LEVEL255': 'is2l-unc-level255', 'EVTOTAL': 'is2l-unc-evtotal', 'FACILITY255': 'is2l-unc-facility255'}
ORDER = ['LEVEL255', 'EVTOTAL', 'REMATCH', 'FACILITY255', 'FACILITYHACKMONS']
TOOL = os.path.join(HERE, 'q7fb.sh')
# lane Z2: NATIVE (LIVE) exefs files: the subsdk9 module and two IPS sets, built by build_z2.py into build/core
GEN_MODE = os.environ.get('IS2L_GEN_MODE', 'POOL')
CORE = os.environ.get('Z2_CORE', os.path.join(Q, 'build', 'core'))
LIVE_BLOCKS = {'pla': {'FACILITYHACKMONS'}, 'scarlet': {'REMATCH', 'FACILITYHACKMONS'}, 'violet': {'REMATCH', 'FACILITYHACKMONS'}}
def live_rows(game, blocks):
    if GEN_MODE != 'NATIVE' or not (LIVE_BLOCKS.get(game, set()) & set(blocks)):
        return None
    r = json.load(open(os.path.join(CORE, game, 'rows.json')))
    hooks = [x for v in r['hooks'].values() for x in v]
    return {'is2l-unc-livegen': r['core'], 'is2l-unc-live': hooks}
NXT = os.path.join(W, 'tools', 'nxtool.sh')
TMP = os.environ.get('TMPDIR', '/tmp')
def sha1(b): return hashlib.sha1(b).hexdigest()
def ext(game): return os.path.join(W, 'extract', game)

_img = {}
def image(game):
    if game not in _img:
        _img[game] = mkrecipe.image(game)
    return _img[game]

def exefs_rows(game, blocks):
    out = {}
    recdir = os.path.join(W, 'caps', 'recipes', game)
    for b in ('LEVEL255', 'EVTOTAL'):
        p = os.path.join(recdir, f'{b}.json')
        if b in blocks and os.path.exists(p):
            out[b] = json.load(open(p))['rows']
    if 'FACILITY255' in blocks and 'LEVEL255' in blocks and game in ('sword', 'shield'):
        img, segs, bid = image(game)
        simg, ssegs, _ = image('sword')
        out['FACILITY255'] = swsh_blocks.f255_rows(game, img, segs, simg, ssegs)
    return out

def put(root, rel, data):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if os.path.lexists(p):
        os.remove(p)
    open(p, 'wb').write(data)

_lua_cache = {}
def sv_main_dynamic(hook_text):
    key = sha1(hook_text.encode())
    if key in _lua_cache:
        return _lua_cache[key]
    B = os.path.join(Q, 'build', 'sv-lua-' + key[:12])
    blua = os.path.join(B, 'main_dynamic.blua')
    if os.path.exists(blua):
        _lua_cache[key] = open(blua, 'rb').read()
        return _lua_cache[key]
    os.makedirs(B, exist_ok=True)
    src = os.path.join(B, 'is2l_battle_hook.lua'); open(src, 'w').write(hook_text)
    LUA = os.path.join(W, 'tools', 'lua-5.4.7', 'lua')
    JAR = os.path.join(W, 'tools', 'src', 'unluac', 'build', 'unluac.jar')
    hb = os.path.join(B, 'hook.blua'); hd = os.path.join(B, 'hook.dis')
    subprocess.run([LUA, os.path.join(W, 'tools', 'scripts', 'luacompile.lua'), src, hb], check=True, stdout=subprocess.DEVNULL)
    subprocess.run(['java', '-Xmx8g', '-jar', JAR, '--disassemble', '-o', hd, hb], check=True)
    md = os.path.join(B, 'main_dynamic.dis')
    subprocess.run(['python3', '-I', os.path.join(W, 'tools', 'scripts', 'luasplice.py'),
                    os.path.join(W, 'sv-work', 'build-sv-b3-20261202', 'main_dynamic.dis'), hd, md, '55'], check=True)
    subprocess.run(['java', '-Xmx8g', '-jar', JAR, '--assemble', '-o', blua, md], check=True)
    subprocess.run([LUA, os.path.join(W, 'tools', 'scripts', 'luacheck.lua'), blua], check=True, stdout=subprocess.DEVNULL)
    os.remove(md)
    _lua_cache[key] = open(blua, 'rb').read()
    return _lua_cache[key]

def romfs_files(game, blocks):
    out = {}
    e = ext(game)
    if game in ('sword', 'shield'):
        if 'REMATCH' in blocks:
            out.update(swsh_blocks.rematch_files(game, e, 'LEVEL255' in blocks))
        out.update(swsh_blocks.facility_files(game, e, TOOL, 'FACILITYHACKMONS' in blocks))
    elif game == 'pla':
        src = os.path.join(e, 'romfs', 'bin', 'pokemon', 'data', 'poke_event_encount.bin')
        tj = os.path.join(TMP, 'q7-pla-ee.json')
        subprocess.run([TOOL, 'dump', 'la-eventencount', src, tj], check=True)
        j = pla_blocks.edit(json.load(open(tj)), blocks)
        if j is not None:
            nj = tj + '.new.json'; nb = tj + '.new.bin'
            json.dump(j, open(nj, 'w'))
            subprocess.run([TOOL, 'build', 'la-eventencount', nj, nb], check=True, stdout=subprocess.DEVNULL)
            out[pla_blocks.PATH] = open(nb, 'rb').read()
    else:
        if not ({'REMATCH', 'FACILITYHACKMONS'} & set(blocks) or ('FACILITY255' in blocks and 'LEVEL255' in blocks)):
            return out
        src = os.path.join(Q, 'data', game, 'C9BA95BBE9B76E05.bin')
        tj = os.path.join(TMP, f'q7-{game}-tr.json')
        subprocess.run([TOOL, 'dump', 'sv-trdata', src, tj], check=True)
        j, rm, fh = sv_blocks.trdata(json.load(open(tj)), game, blocks)
        nj = tj + '.new.json'; nb = tj + '.new.bin'
        json.dump(j, open(nj, 'w'))
        subprocess.run([TOOL, 'build', 'sv-trdata', nj, nb], check=True, stdout=subprocess.DEVNULL)
        P3 = 'world/data/trainer/trdata/trdata_array.bin'
        out['romfs/' + P3] = open(nb, 'rb').read()
        P1 = 'script/lua/bin/release/main/main.blua'
        P2 = 'script/lua/bin/release/main_dynamic/main_dynamic.blua'
        if rm or fh:
            out['romfs/' + P2] = sv_main_dynamic(sv_blocks.lua_hook(rm, fh))
        td = os.path.join(TMP, f'q7-{game}-data.trpfd')
        subprocess.run([NXT, 'trpfd-loose', os.path.join(e, 'romfs', 'arc', 'data.trpfd'), td, P1, P2, P3], check=True, stdout=subprocess.DEVNULL)
        subprocess.run([NXT, 'trpfd-check', td, P1, P2, P3], check=True, stdout=subprocess.DEVNULL)
        out['romfs/arc/data.trpfd'] = open(td, 'rb').read()
    return out

def build_game(game, blocks, gdir):
    meta = GAMES[game]
    subprocess.run(['cp', '-al', os.path.join(PKG, PKGDIR[game]), gdir], check=True)
    img, segs, bid = image(game)
    patched = bytearray(img)
    rows = exefs_rows(game, blocks)
    for b in ORDER:
        if b not in rows:
            continue
        ips = capply.ips32(rows[b])
        put(gdir, f'atmosphere/exefs_patches/{FOLDER[b]}/{bid}.ips', ips)
        txt = f'@nsobid-{bid}\n@flag offset_shift 0x100\n\n@enabled\n' + ''.join(f'{int(r["addr"], 16):08X} {r["patched"].upper()}\n' for r in rows[b]) + '@stop\n'
        put(gdir, f'emulator/{meta["tid"]}/{FOLDER[b]}/exefs/{bid}.pchtxt', txt.encode())
        patched = capply.apply(patched, rows[b], check=True)
    lr = live_rows(game, blocks)
    if lr:
        for folder, rws in lr.items():
            put(gdir, f'atmosphere/exefs_patches/{folder}/{bid}.ips', capply.ips32(rws))
            txt = f'@nsobid-{bid}\n@flag offset_shift 0x100\n\n@enabled\n' + ''.join(f'{int(r["addr"], 16):08X} {r["patched"].upper()}\n' for r in rws) + '@stop\n'
            put(gdir, f'emulator/{meta["tid"]}/{folder}/exefs/{bid}.pchtxt', txt.encode())
            patched = capply.apply(patched, rws, check=True)
        nso = open(os.path.join(CORE, game, 'subsdk9'), 'rb').read()
        put(gdir, f'atmosphere/contents/{meta["tid"]}/exefs/subsdk9', nso)
        put(gdir, f'emulator/{meta["tid"]}/is2l-unc-livegen/exefs/subsdk9', nso)
    for rel, data in romfs_files(game, blocks).items():
        put(gdir, f'atmosphere/contents/{meta["tid"]}/{rel}', data)
    app = {'pla': {'LEVEL255', 'FACILITY255', 'FACILITYHACKMONS'}}.get(game, set(ORDER))
    return {'game': game, 'blocks': [b for b in ORDER if b in blocks and b in app], 'build_id': bid, 'patched_main_sha1': sha1(bytes(patched))}

def tree(d):
    out = {}
    for root, _, files in os.walk(d):
        for f in files:
            p = os.path.join(root, f)
            out[os.path.relpath(p, d)] = sha1(open(p, 'rb').read())
    return out

def tree_sha(t):
    return sha1(''.join(f'{v}  {k}\n' for k, v in sorted(t.items())).encode())

def main_sha_from_tree(game, d):
    img, segs, bid = image(game)
    x = bytearray(img)
    base = os.path.join(d, 'atmosphere', 'exefs_patches')
    if os.path.isdir(base):
        for f in sorted(os.listdir(base)):
            p = os.path.join(base, f, f'{bid}.ips')
            if os.path.exists(p):
                x = capply.apply_ips32(x, open(p, 'rb').read())
    return sha1(bytes(x))

def write_sums(d):
    with open(os.path.join(d, 'SHA1SUMS'), 'w') as f:
        for k, v in sorted(tree(d).items()):
            if k != 'SHA1SUMS':
                f.write(f'{v}  {k}\n')

def main(out, blocks):
    if os.path.exists(out):
        raise SystemExit(f'refusing existing folder {out}')
    os.makedirs(out)
    games = os.environ.get('Q7_GAMES', 'sword,shield,pla,scarlet,violet').split(',')
    gate = []
    for g in games:
        gate.append(build_game(g, blocks, os.path.join(out, PKGDIR[g])))
        print(gate[-1], flush=True)
    json.dump(gate, open(os.path.join(out, 'gate.json'), 'w'), indent=1)
    write_sums(out)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])
