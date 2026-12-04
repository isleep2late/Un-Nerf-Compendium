#!/usr/bin/env python3
"""Un-Nerf blocks for Gen 4 hack ROMs (lane R8c, extended by lane H1 with lane R8a's Gen 4 display fix). UNTESTED DRAFT.

One line per block below; comment a line out (#) to leave that block out:
    python3 r8c_gen4.py <hack key> <hack's Un-Nerf ROM> --out <new ROM>
The block code is lane E2's (../e2-gen45/gen4/blocks_gen4.py + e2gen4.py, round 6 caps_gen4.py), imported unchanged.
What this file adds: every round 6 code site is found in the hack's own ARM9/overlay by a masked signature taken from
the retail ROM (tools/sigloc.py), never by the retail address; E2's facility sites were already found by pattern, and
REMATCH finds each leader's talk script by its battle command."""
import argparse, copy, hashlib, json, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PG = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(HERE, 'tools'))
sys.path.insert(0, os.path.join(PG, 'e2-gen45', 'gen4'))
sys.path.insert(0, os.path.join(PG, 'blocks7-gen4', 'tools'))
import blocks_gen4 as B
sys.path.insert(0, os.path.join(HERE, 'gen4'))
import display_gen4 as R8A   # noqa: E402  lane R8a's display fix (copy in this folder), hooked into E2's LEVEL255
import sigloc

BLOCKS = [
    "LEVEL255",
    "EVTOTAL",
    "REMATCH",
    "FACILITY255",
    "FACILITYHACKMONS",
]

HACKS = {
    # key: (game code, engine key, rematch roster, display name, retail ROM the signatures come from)
    # Platinum's round 6 sites are addresses in the Un-Nerf C build (overlays moved 0x3C0), so its signatures come from
    # that build; the masked signature finds the same code in the binary hack at the hack's own addresses.
    'frp': ('CPUE', 'PT', 'platinum', 'Following Renegade Platinum 2.0',
            os.path.join(PG, 'platinum', 'out-q4c', 'Platinum_UnNerf_Postgame.nds')),
}
HACKS['frp+pieces'] = HACKS['frp']      # the same hack over its base-pieces build (r8c_base4.py)
C6KEY = {'DP': 'DP', 'PT': 'PT', 'HG': 'HGSS'}
_RETAIL_SITES = copy.deepcopy(B.C6.SITES)


def relocate(src, key):
    """Return the round 6 site list with each address found by signature in the hack, plus the signature report."""
    code, g, gj, name, retail_path = HACKS[key]
    retail = bytearray(open(retail_path, 'rb').read())
    hack = bytearray(src)
    out, rep, mods = [], [], {}
    for blk, sid, reg, addr, old, new, what in _RETAIL_SITES[C6KEY[g]]['sites']:
        if reg not in mods:
            mods[reg] = (B.C6.load(retail, reg), B.C6.load(hack, reg))
        rm, hm = mods[reg]
        ro = addr - rm['ram']
        if bytes(rm['data'][ro:ro + len(old) // 2]).hex() != old:
            raise SystemExit('retail ROM does not hold the site %s' % sid)
        ho, sig, lead = sigloc.locate(bytes(rm['data']), bytes(hm['data']), ro, len(old) // 2)
        haddr = hm['ram'] + ho
        n = len(old) // 2
        mask = sigloc.site_mask(bytes(rm['data']), ro, n)
        curb = bytes(hm['data'][ho:ho + n])
        cur = curb.hex()
        state = 'retail' if sigloc.same_masked(curb, bytes.fromhex(old), mask) else ('patched' if cur == new else 'hack-changed')
        if state == 'retail' and cur != old:
            # BL pairs / literal pointers inside the site differ from the reference build: take the hack's own bytes as
            # the retail bytes; the new code may only keep a BL whose target is the same function in both builds.
            if haddr != addr and any(m == 0 for m in mask[:len(bytes.fromhex(new))]):
                raise SystemExit('%s: site %s moved and holds relative code; not handled' % (name, sid))
            ref = bytes(rm['data'][ro:ro + n])
            for k in range(0, n - 3, 2):     # BL pairs inside the site must be the same call (same address, same target)
                h1, h2 = struct.unpack_from('<HH', ref, k)
                if (h1 & 0xF800) == 0xF000 and (h2 & 0xE800) == 0xE800 and curb[k:k + 4] != ref[k:k + 4]:
                    raise SystemExit('%s: site %s calls a different function than the reference build' % (name, sid))
            old = cur
        rep.append(dict(block=blk, site=sid, reg=reg, retail_ram='0x%08X' % addr, hack_ram='0x%08X' % haddr,
                        signature=sig, site_at=lead, state=state))
        if state == 'hack-changed':
            raise SystemExit('%s: site %s holds %s, not the retail %s: the hack changes it' % (name, sid, cur, old))
        out.append((blk, sid, reg, haddr, old, new, what))
    return out, rep


def _hack_rematch():
    """E2's build_rematch with one change for hacks whose trainer-name bank has more entries than trainers (FRP: 1066
    trainers, 1201 names; the extra entries are placeholders no trainer reads): new trainer k takes name slot k
    (overwriting a placeholder, or appended) instead of requiring names == trainers."""
    import inspect, textwrap
    src = inspect.getsource(B.build_rematch)
    a = "if len(names) != n0 or"
    b = "names.append(list(names[tid]))"
    if src.count(a) != 1 or src.count(b) != 1:
        raise SystemExit('E2 build_rematch changed; re-check this wrapper')
    src = src.replace(a, "if len(names) < n0 or").replace(b, "_setname(names, new_id, list(names[tid]))")
    ns = B.__dict__
    def _setname(names, k, v):
        if k < len(names):
            names[k] = v
        elif k == len(names):
            names.append(v)
        else:
            raise SystemExit('name slot gap')
    ns['_setname'] = _setname
    exec(compile(src, B.__file__ + ':build_rematch(r8c)', 'exec'), ns)


_hack_rematch()
_retail_find_talk = B.find_talk_entry


def _find_talk_entry(eng, f, tid):
    """E2's finder first (a battle command naming the trainer); else, for hacks that pick the team at run time (FRP's
    Elite Four and Champion: setvar 0x8004 <trainer>, then battle 0x8004), the setvar of the trainer id into 0x8004
    with a battle 0x8004 in the same file. The talk entry is then chosen by E2's rule (nearest entry before it that
    starts with lockall, else the nearest entry, as E2 does)."""
    r = _retail_find_talk(eng, f, tid)
    if r:
        return r
    op = eng['op']
    pat = struct.pack('<HHH', op['setvar'], 0x8004, tid)
    p = f.find(pat)
    if p < 0 or struct.pack('<HH', op['battle'], 0x8004) not in f:
        return None
    ents = B.script_entries(f)
    cands = sorted([(o, i) for i, o in enumerate(ents) if o <= p], reverse=True)
    lock = struct.pack('<H', op['lockall'])
    for o, i in cands:
        if lock in f[o:o + 10]:
            return i, o, p
    return (cands[0][1], cands[0][0], p) if cands else None


B.find_talk_entry = _find_talk_entry


def free_vars(src, g, preferred):
    """Saved vars (0x4020-0x411F) the hack's scripts never name (u16 scan at every offset of every script file) and its
    ARM9/field overlay never hold as a 32-bit literal; the retail free list first, then the rest in order."""
    d = bytearray(src)
    scr = B.Narc(B.read_file(d, B.fnt_id(d, B.ENG[g]['scr'])))
    blob = b'\xff'.join(scr.files)
    code = bytes(B.C6.load(d, 'arm9')['data']) + bytes(B.C6.load(d, 'ov5')['data'])
    lits = set(struct.unpack_from('<I', code, i)[0] for i in range(0, len(code) - 3, 4))
    cand = list(preferred or []) + [v for v in range(0x4020, 0x4120) if v not in (preferred or [])]
    return [v for v in cand if struct.pack('<H', v) not in blob and v not in lits]


def build(src, blocks, key):
    code, g, gj, name, _ = HACKS[key]
    if bytes(src[0x0C:0x10]).decode('ascii', 'replace') != code:
        raise SystemExit('%s: game code is not %s' % (name, code))
    sites, rep = relocate(src, key)
    saved_sites, saved_game, saved_vars = B.C6.SITES[C6KEY[g]]['sites'], B.GAMES[code], B.ENG[g]['vars']
    B.C6.SITES[C6KEY[g]]['sites'] = sites
    B.GAMES[code] = (g, gj, name, src[0x1E])
    B.ENG[g]['vars'] = free_vars(src, g, saved_vars)
    try:
        d, info = B.build(src, blocks)
    finally:
        B.C6.SITES[C6KEY[g]]['sites'] = saved_sites
        B.GAMES[code] = saved_game
        B.ENG[g]['vars'] = saved_vars
    info['sigloc'] = rep
    info['sites'] = sites
    return d, info


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('hack', choices=sorted(HACKS))
    ap.add_argument('rom')
    ap.add_argument('--out')
    ap.add_argument('--blocks')
    a = ap.parse_args()
    blocks = [b.strip() for b in a.blocks.split(',') if b.strip()] if a.blocks is not None else list(BLOCKS)
    if 'FACILITY255' in blocks and 'LEVEL255' not in blocks:
        raise SystemExit('FACILITY255 needs LEVEL255')
    src = open(a.rom, 'rb').read()
    d, info = build(src, blocks, a.hack)
    if a.out:
        if os.path.abspath(a.out) == os.path.abspath(a.rom):
            raise SystemExit('refusing to overwrite the input')
        open(a.out, 'wb').write(d)
    print(HACKS[a.hack][3], ','.join(blocks) or '(none)', hashlib.sha1(d).hexdigest())
    for r in info['sigloc']:
        print(' ', r['block'], r['site'], r['reg'], r['retail_ram'], '->', r['hack_ram'], r['state'])
    return 0


if __name__ == '__main__':
    sys.exit(main())
