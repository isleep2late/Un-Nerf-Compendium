#!/usr/bin/env python3
"""Un-Nerf blocks for Gen 5 hack ROMs (lane R8c, extended by lane H1 with lane R8a's Gen 5 fix): Blaze Black 2 / Volt White 2 Redux 1.4.1 and their EVless builds.
UNTESTED DRAFT.

One line per block below; comment a line out (#) to leave it out:
    python3 r8c_gen5.py <hack key> <hack's Un-Nerf ROM> --out <new ROM>
The block code is lane E2's (../e2-gen45/gen5/blocks_gen5.py + e2gen5.py, round 6 ../gen5/bcaps/caps.py), imported
unchanged. Every Gen 5 site there is already found by a masked byte pattern in the module that holds it (never by a
retail address), so the hack's moved battle overlay (ov167 sits 0x180 lower and is 0x180 larger in Redux) is handled
by the same patterns. REMATCH finds each leader by trainer name and battle command."""
import argparse, hashlib, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PG = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(PG, 'gen5', 'bcaps'))
sys.path.insert(0, os.path.join(PG, 'e2-gen45', 'gen5'))
import blocks_gen5 as B
sys.path.insert(0, os.path.join(HERE, 'gen5'))
import display_gen5 as R8A   # noqa: E402  lane R8a's display fix (copy in this folder), hooked into E2's LEVEL255

BLOCKS = [
    "LEVEL255",
    "EVTOTAL",
    "REMATCH",
    "FACILITY255",
    "FACILITYHACKMONS",
]

HACKS = {
    # key: (game code, rematch roster, display name, blocks the hack itself already decides)
    'bb2r': ('IREO', 'black2', 'Blaze Black 2 Redux 1.4.1', {}),
    # EVless: Pokemon give no EVs in battle (the hack zeroes the yields in its personal data), but vitamins and wings
    # still give EVs (item data and code are the same as the normal build), so EVTOTAL still matters and is kept.
    'bb2r-evless': ('IREO', 'black2', 'Blaze Black 2 Redux EVless 1.4.1', {}),
    'vw2r': ('IRDO', 'white2', 'Volt White 2 Redux 1.4.1', {}),
    'vw2r-evless': ('IRDO', 'white2', 'Volt White 2 Redux EVless 1.4.1', {}),
}

for _k in list(HACKS):
    HACKS[_k + '+pieces'] = HACKS[_k]       # the same hack over its base-pieces build (r8c_base5.py)


def _hack_rematch():
    """E2's build_rematch with one change: Redux's trainer-name text (a/0/0/2 member 382) holds 2326 entries for 891
    trainers; entries 891 on are leftover copies of the trainer-dialogue text (member 381), which the game reads from 381.
    New trainer k takes name entry k (overwriting a leftover copy, or appended) instead of requiring names == trainers."""
    import inspect
    src = inspect.getsource(B.build_rematch)
    reps = [("if len(names) != len(T) or", "if len(names) < len(T) or"),
            ("names.append(names[tid])", "_setname(names, len(T) - 1, names[tid])"),
            ("X[NAMES[fam]] = text_append(X[NAMES[fam]], names[n_names0:])",
             "X[NAMES[fam]] = text_append(X[NAMES[fam]], names[n_names0:]) if not _OVER else text_encode(X[NAMES[fam]], names)")]
    for a, b in reps:
        if src.count(a) != 1:
            raise SystemExit('E2 build_rematch changed; re-check this wrapper (%s)' % a)
        src = src.replace(a, b)
    src = src.replace("    names = text_decode(X[NAMES[fam]])", "    names = text_decode(X[NAMES[fam]])\n    _OVER.clear()")
    ns = B.__dict__
    ns['_OVER'] = []

    def _setname(names, k, v):
        if k < len(names):
            names[k] = v
            ns['_OVER'].append(k)
        elif k == len(names):
            names.append(v)
        else:
            raise SystemExit('name slot gap')
    ns['_setname'] = _setname
    exec(compile(src, B.__file__ + ':build_rematch(r8c)', 'exec'), ns)


_hack_rematch()


def build(src, blocks, key):
    code, gj, name, skip = HACKS[key]
    if bytes(src[0x0C:0x10]).decode('ascii', 'replace') != code:
        raise SystemExit('%s: game code is not %s' % (name, code))
    for b in blocks:
        if b in skip:
            raise SystemExit('%s: block %s is left out for this hack: %s' % (name, b, skip[b]))
    saved = B.GAMES[code]
    B.GAMES[code] = (gj, name, saved[2])
    try:
        return B.build(src, blocks)
    finally:
        B.GAMES[code] = saved


def blocks_for(key):
    return [b for b in BLOCKS if b not in HACKS[key][3]]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('hack', choices=sorted(HACKS))
    ap.add_argument('rom')
    ap.add_argument('--out')
    ap.add_argument('--blocks')
    a = ap.parse_args()
    blocks = [b.strip() for b in a.blocks.split(',') if b.strip()] if a.blocks is not None else blocks_for(a.hack)
    src = open(a.rom, 'rb').read()
    d, info = build(src, blocks, a.hack)
    if a.out:
        if os.path.abspath(a.out) == os.path.abspath(a.rom):
            raise SystemExit('refusing to overwrite the input')
        open(a.out, 'wb').write(d)
    print(info['game'], ','.join(blocks), hashlib.sha1(d).hexdigest())
    for r in info['caps_rows'][:80]:
        print(' ', r.get('block'), r.get('where', '')[:60], r.get('ram'), r.get('what', '')[:50])
    return 0


if __name__ == '__main__':
    sys.exit(main())
