#!/bin/bash
set -e
R=/path/to/AI/is2l-cloud/unc-gbjp/work/oak/rgb-jp
B=$R/b9
CI=$R/cleaninputs
OUT=${1:-$B/build}
export PATH=/path/to/AI/is2l-cloud/scratch/v103-w11-builds/src/rgbds-0.6.1:$PATH
mkdir -p $OUT
for k in midori ao; do N=$( [ $k = midori ] && echo Midori || echo Ao ); /path/to/.local/bin/rgbasm --version >/dev/null; PATH=/path/to/.local/bin:$PATH python3 -B $B/out/tools/build_jp.py $k "$CI/Pocket Monsters - $N (Japan) (SGB Enhanced).gb" $OUT/$k > $OUT/$k.log 2>&1; head -c 70 $OUT/$k.log; echo; done
python3 -B -c "
import sys; sys.path.insert(0, '$B/out/tools')
import postgame_data as P
P.check_old_blocks(P.blocks_from_tree('$B/en'))
P.write_inc('$B/en/engine/unnerf_postgame_tables.asm', False)
import regen_data as RG
assert RG.check_tree('$B/en')
RG.write_tables('$B/en/engine/unnerf_regen_tables.asm')
import glitchlib as GL
import missingno as MN
rows = {}
mns = {}
for g in ('red', 'green', 'blue'):
    d = open('$CI/Pocket Monsters - %s (English translation) [pocketrgb-en v1.0.1 5ca72647].gbc' % g.capitalize(), 'rb').read()
    r = GL.analyse(d, 'en')
    rows[g] = []
    for i in GL.SAFE_LISTS[g]:
        assert r['glitch'][i]['safe'], (g, hex(i), r['glitch'][i]['reasons'])
        rows[g].append((i, r['glitch'][i]['real_species'], r['glitch'][i]['dex']))
    mns[g] = MN.pick(d, 'en')
    rows[g].append((mns[g]['index'], mns[g]['index'], 0))
assert rows['red'] == rows['green'] and mns['red'] == mns['green']
nl = chr(10)
open('$B/en/engine/unnerf_missingno_consts.asm', 'w').write(nl.join(['IF DEF(_BLUE)'] + MN.inc_lines(mns['blue']) + ['ELSE'] + MN.inc_lines(mns['red']) + ['ENDC']) + nl)
open('$B/en/engine/unnerf_missingno_tables.asm', 'w').write(nl.join(['IF DEF(_BLUE)'] + MN.table_lines(mns['blue']) + ['ELSE'] + MN.table_lines(mns['red']) + ['ENDC']) + nl)
import os
Lr, Cr = GL.inc_lines(rows['red'])
Lb, Cb = GL.inc_lines(rows['blue'])
nl = chr(10)
open('$B/en/engine/unnerf_glitch_tables.asm', 'w').write(nl.join(['IF DEF(_BLUE)'] + Lb + ['ELSE'] + Lr + ['ENDC']) + nl)
open('$B/en/engine/unnerf_glitch_consts.asm', 'w').write(nl.join(['IF DEF(_BLUE)'] + Cb + ['ELSE'] + Cr + ['ENDC']) + nl)
"
python3 -B $B/out/tools/make_en_diff.py $R/en-base $B/en > $B/out/source/pocketrgb-en-unnerf.diff
rm -rf $OUT/en; mkdir -p $OUT/en; (cd $R/en-base && git archive HEAD) | tar -x -C $OUT/en
(cd $OUT/en && patch -p1 -s < $B/out/source/pocketrgb-en-unnerf.diff && make -j32 > ../en-make.log 2>&1)
python3 -B -c "
import sys, json; sys.path.insert(0, '$B/out/tools')
import glitchlib as GL, gcity, missingno as MN
R = {}
for g in ('red', 'green', 'blue'):
    c = open('$CI/Pocket Monsters - %s (English translation) [pocketrgb-en v1.0.1 5ca72647].gbc' % g.capitalize(), 'rb').read()
    o = open('$OUT/en/pocket%s.gbc' % g, 'rb').read()
    rows, rc, ro = GL.check_game(g, c, o)
    gi = gcity.check(c, o)
    gi.pop('cell_list')
    sym = {}
    for line in open('$OUT/en/pocket%s.sym' % g):
        t = line.split()
        if len(t) == 2 and ':' in t[0]:
            bk, ad = t[0].split(':')
            sym[t[1]] = int(bk, 16) * 0x4000 + int(ad, 16) - (0x4000 if int(bk, 16) else 0)
    mp = MN.pick(c, 'en')
    mi = MN.check_out(o, 'en', mp, sym['UnNerfMissingNoHeader'])
    R[g] = {'glitch_mons': [['%02x' % i, '%02x' % r, d] for i, r, d in rows] + [[mi['index'], mi['index'], 0]], 'missingno': mi, 'glitch_city': gi}
json.dump(R, open('$OUT/en-glitch.json', 'w'), indent=1)
print('en glitch checks ok', {g: v['glitch_mons'] for g, v in R.items()})
"
sha1sum $OUT/en/pocket*.gbc
