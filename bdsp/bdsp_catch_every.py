#!/usr/bin/env python3
import os
import shutil
import sys

import UnityPy

PLACE = [
    ('d', 200, 'night', 0, 198, 11, 11, 200, 11, 11),
    ('d', 361, 'swayGrass', 0, 187, 11, 11, 79, 11, 11),
    ('d', 361, 'swayGrass', 2, 188, 12, 12, 79, 12, 12),
    ('d', 364, 'swayGrass', 0, 246, 6, 6, 234, 6, 6),
    ('d', 364, 'swayGrass', 2, 246, 7, 7, 234, 7, 7),
    ('d', 368, 'night', 0, 198, 17, 17, 200, 17, 17),
    ('d', 369, 'night', 0, 198, 18, 18, 200, 18, 18),
    ('d', 370, 'night', 0, 198, 19, 19, 200, 19, 19),
    ('d', 371, 'night', 0, 198, 20, 20, 200, 20, 20),
    ('d', 372, 'night', 0, 198, 21, 21, 200, 21, 21),
    ('d', 375, 'swayGrass', 0, 352, 25, 25, 371, 25, 25),
    ('d', 375, 'swayGrass', 1, 352, 26, 26, 371, 26, 26),
    ('d', 400, 'ground_mons', 4, 122, 29, 29, 431, 29, 29),
    ('d', 400, 'ground_mons', 8, 122, 30, 30, 431, 30, 30),
    ('d', 400, 'gbaRuby', 0, 122, 30, 30, 431, 30, 30),
    ('d', 400, 'gbaSapp', 0, 122, 30, 30, 431, 30, 30),
    ('d', 400, 'gbaEme', 0, 122, 30, 30, 431, 30, 30),
    ('d', 400, 'gbaFire', 0, 122, 30, 30, 431, 30, 30),
    ('d', 400, 'gbaLeaf', 0, 122, 30, 30, 431, 30, 30),
    ('d', 407, 'ground_mons', 1, 423, 40, 40, 431, 40, 40),
    ('d', 407, 'ground_mons', 4, 122, 41, 41, 432, 41, 41),
    ('d', 407, 'ground_mons', 8, 122, 42, 42, 432, 42, 42),
    ('d', 407, 'gbaRuby', 0, 122, 42, 42, 432, 42, 42),
    ('d', 407, 'gbaSapp', 0, 122, 42, 42, 432, 42, 42),
    ('d', 407, 'gbaEme', 0, 122, 42, 42, 432, 42, 42),
    ('d', 407, 'gbaFire', 0, 122, 42, 42, 432, 42, 42),
    ('d', 407, 'gbaLeaf', 0, 122, 42, 42, 432, 42, 42),
    ('d', 420, 'ground_mons', 11, 43, 22, 22, 432, 50, 50),
    ('d', 420, 'ground_mons', 10, 69, 22, 22, 127, 52, 52),
    ('d', 487, 'water_mons', 4, 87, 40, 55, 363, 35, 45),
    ('d', 487, 'water_mons', 2, 73, 40, 55, 364, 40, 55),
    ('d', 489, 'water_mons', 4, 87, 40, 55, 363, 35, 45),
    ('d', 489, 'water_mons', 2, 73, 40, 55, 364, 40, 55),
    ('p', 200, 'night', 0, 200, 11, 11, 198, 11, 11),
    ('p', 362, 'ground_mons', 1, 74, 14, 14, 434, 14, 14),
    ('p', 362, 'ground_mons', 9, 74, 15, 15, 434, 15, 15),
    ('p', 362, 'ground_mons', 11, 74, 16, 16, 434, 16, 16),
    ('p', 362, 'gbaRuby', 1, 74, 15, 15, 434, 15, 15),
    ('p', 362, 'gbaSapp', 1, 74, 15, 15, 434, 15, 15),
    ('p', 362, 'gbaFire', 1, 74, 15, 15, 434, 15, 15),
    ('p', 362, 'gbaLeaf', 1, 74, 15, 15, 434, 15, 15),
    ('p', 364, 'swayGrass', 0, 234, 6, 6, 246, 6, 6),
    ('p', 364, 'swayGrass', 2, 234, 7, 7, 246, 7, 7),
    ('p', 368, 'night', 0, 200, 17, 17, 198, 17, 17),
    ('p', 369, 'night', 0, 200, 18, 18, 198, 18, 18),
    ('p', 370, 'night', 0, 200, 19, 19, 198, 19, 19),
    ('p', 371, 'night', 0, 200, 20, 20, 198, 20, 20),
    ('p', 372, 'night', 0, 200, 21, 21, 198, 21, 21),
    ('p', 375, 'swayGrass', 0, 371, 25, 25, 352, 25, 25),
    ('p', 375, 'swayGrass', 1, 371, 26, 26, 352, 26, 26),
    ('p', 392, 'ground_mons', 4, 185, 23, 23, 434, 23, 23),
    ('p', 392, 'ground_mons', 8, 185, 24, 24, 434, 24, 24),
    ('p', 392, 'gbaRuby', 0, 185, 24, 24, 434, 24, 24),
    ('p', 392, 'gbaSapp', 0, 185, 24, 24, 434, 24, 24),
    ('p', 392, 'gbaFire', 0, 185, 24, 24, 434, 24, 24),
    ('p', 404, 'ground_mons', 1, 423, 28, 28, 434, 28, 28),
    ('p', 404, 'ground_mons', 4, 185, 29, 29, 435, 29, 29),
    ('p', 404, 'ground_mons', 8, 185, 30, 30, 435, 30, 30),
    ('p', 404, 'gbaRuby', 0, 185, 30, 30, 435, 30, 30),
    ('p', 404, 'gbaSapp', 0, 185, 30, 30, 435, 30, 30),
    ('p', 404, 'gbaEme', 0, 185, 30, 30, 435, 30, 30),
    ('p', 404, 'gbaFire', 0, 185, 30, 30, 435, 30, 30),
    ('p', 404, 'gbaLeaf', 0, 185, 30, 30, 435, 30, 30),
    ('p', 412, 'ground_mons', 5, 315, 51, 51, 435, 51, 51),
    ('p', 420, 'ground_mons', 11, 43, 22, 22, 123, 52, 52),
    ('p', 487, 'water_mons', 4, 364, 40, 55, 86, 35, 45),
    ('p', 487, 'water_mons', 2, 73, 40, 55, 87, 40, 55),
    ('p', 489, 'water_mons', 4, 364, 40, 55, 86, 35, 45),
    ('p', 489, 'water_mons', 2, 73, 40, 55, 87, 40, 55),
]

UG_BOTH = 1


def patch_field(env):
    tabs = {}
    for o in env.objects:
        if o.type.name == 'MonoBehaviour':
            t = o.read_typetree()
            if t.get('m_Name') in ('FieldEncountTable_d', 'FieldEncountTable_p'):
                tabs[t['m_Name'][-1]] = (o, t)
    if set(tabs) != {'d', 'p'}:
        raise SystemExit('refusing: FieldEncountTable_d/_p not found (is this Dpr/scriptableobjects/gamesettings?)')
    n = 0
    for ver, zone, lst, idx, om, olo, ohi, nm, nlo, nhi in PLACE:
        o, t = tabs[ver]
        z = [z for z in t['table'] if z['zoneID'] == zone][0]
        s = z[lst][idx]
        if (s['monsNo'], s['minlv'], s['maxlv']) == (nm, nlo, nhi):
            continue
        if (s['monsNo'], s['minlv'], s['maxlv']) != (om, olo, ohi):
            raise SystemExit('refusing: unexpected slot %s zone %d %s[%d] = %r' % (ver, zone, lst, idx, s))
        s['monsNo'], s['minlv'], s['maxlv'] = nm, nlo, nhi
        n += 1
    for o, t in tabs.values():
        o.save_typetree(t)
    return n


def patch_ug(env):
    n = 0
    seen = 0
    for o in env.objects:
        if o.type.name != 'MonoBehaviour':
            continue
        t = o.read_typetree()
        name = t.get('m_Name', '')
        if name.startswith('UgEncount_'):
            seen += 1
            for e in t['table']:
                if e['version'] != UG_BOTH:
                    e['version'] = UG_BOTH
                    n += 1
            o.save_typetree(t)
        elif name == 'UgSpecialPokemon':
            seen += 1
            for e in t['Sheet1']:
                r = max(e['Dspecialrate'], e['Pspecialrate'])
                if e['version'] != UG_BOTH or e['Dspecialrate'] != r or e['Pspecialrate'] != r:
                    e['version'] = UG_BOTH
                    e['Dspecialrate'] = e['Pspecialrate'] = r
                    n += 1
            o.save_typetree(t)
    if not seen:
        raise SystemExit('refusing: no UgEncount_* tables (is this UnderGround/data/ugdata?)')
    return n


def run(path):
    env = UnityPy.load(path)
    names = {o.read().m_Name for o in env.objects if o.type.name == 'MonoBehaviour' and o.read().m_Name in ('FieldEncountTable_d', 'UgSpecialPokemon')}
    if 'FieldEncountTable_d' in names:
        n = patch_field(env)
    elif 'UgSpecialPokemon' in names:
        n = patch_ug(env)
    else:
        raise SystemExit('refusing: %s is neither gamesettings nor ugdata' % path)
    if n == 0:
        print(path, 'already patched, left unchanged')
        return
    if not os.path.exists(path + '.bak'):
        shutil.copyfile(path, path + '.bak')
    data = env.file.save(packer='original')
    open(path, 'wb').write(data)
    print(path, 'entries changed:', n)


def main(argv):
    if not argv:
        print('usage: bdsp_catch_every.py <romfs>/Data/StreamingAssets/AssetAssistant/Dpr/scriptableobjects/gamesettings <romfs>/Data/StreamingAssets/AssetAssistant/UnderGround/data/ugdata')
        return 1
    for p in argv:
        run(p)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
