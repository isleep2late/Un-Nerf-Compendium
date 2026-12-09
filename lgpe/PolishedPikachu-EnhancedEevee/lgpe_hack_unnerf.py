import os, sys, hashlib
HACK = '4fbd541fcc2f096148d1e44ed617753b8da02bbf'
RETAIL = '793eb6943972149229380312af067700872fd55a'
REL = os.path.join('romfs', 'bin', 'pokelib', 'waza', 'waza_data.bin')


def main(root):
    if not os.path.isdir(root):
        raise SystemExit('not a folder: ' + root)
    found = 0
    for dp, _, fs in os.walk(root):
        for fn in fs:
            p = os.path.join(dp, fn)
            if fn != 'waza_data.bin' or not p.endswith(REL):
                continue
            h = hashlib.sha1(open(p, 'rb').read()).hexdigest()
            found += 1
            if h == HACK:
                os.replace(p, p + '.hack-nerfed.bak')
                print('un-nerfed (moved the hack move table aside):', p)
            elif h == RETAIL:
                print('retail move table, left alone:', p)
            else:
                raise SystemExit(f'unknown waza_data.bin {h}: {p} (nothing changed)')
    if not found:
        print('no hack move table found; the folder is already un-nerfed or is not the hack')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: lgpe_hack_unnerf.py <the hack mod folder>')
    main(sys.argv[1])
