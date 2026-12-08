#!/usr/bin/env python3
import json
import os
import re
import sys

src = os.path.abspath(sys.argv[1])
out = os.path.abspath(sys.argv[2])


def write(path, text):
    path = os.path.join(out, path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    old = None
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            old = f.read()
    if old != text:
        with open(path, 'w', encoding='utf-8') as f:
            f.write(text)


def guard(s):
    return re.sub(r'\W', '_', s).upper()


meson = open(os.path.join(src, 'generated/meson.build'), encoding='utf-8').read()
gens = {}
for m in re.finditer(r"'(\w+)':\s*\{\s*'type':\s*'(\w+)',\s*'tag':\s*'(\w+)'", meson):
    gens[m.group(1)] = (m.group(2), m.group(3))

for name, (kind, tag) in gens.items():
    txt = os.path.join(src, 'generated', name + '.txt')
    if not os.path.exists(txt):
        continue
    members = []
    for line in open(txt, encoding='utf-8'):
        line = line.split('//')[0].split('#')[0].strip()
        if not line:
            continue
        members.append(line)
    g = 'POKEPLATINUM_GENERATED_' + guard(name) + '_H'
    lines = ['#ifndef ' + g, '#define ' + g, '', 'enum ' + tag + ' {']
    if kind == 'mask':
        for i, mbr in enumerate(members):
            if '=' in mbr:
                lines.append('    ' + mbr + ',')
            else:
                lines.append('    %s = %d,' % (mbr, 1 << i))
    else:
        for mbr in members:
            lines.append('    ' + mbr + ',')
    lines += ['};', '', '#endif', '']
    write('generated/%s.h' % name, '\n'.join(lines))

textdir = os.path.join(src, 'res/text')
for fn in sorted(os.listdir(textdir)):
    if not fn.endswith('.json'):
        continue
    try:
        d = json.load(open(os.path.join(textdir, fn), encoding='utf-8'))
    except Exception:
        continue
    if not isinstance(d, dict) or 'messages' not in d:
        continue
    stem = fn[:-5]
    g = 'MSGENC_' + guard(stem) + '_H'
    lines = ['#ifndef ' + g, '#define ' + g, '']
    for i, m in enumerate(d['messages']):
        lines.append('#define %s %d' % (m['id'], i))
    lines.append('#define %s_ENTRY_COUNT %d' % (guard(stem), len(d['messages'])))
    lines += ['', '#endif', '']
    write('res/text/bank/%s.h' % stem, '\n'.join(lines))

mapsdir = os.path.join(src, 'res/field/maps')
for stem in sorted(os.listdir(mapsdir)):
    ev = os.path.join(mapsdir, stem, 'events.json')
    if not os.path.exists(ev):
        continue
    d = json.load(open(ev, encoding='utf-8'))
    lines = []
    for i, o in enumerate(d.get('object_events', [])):
        if 'clone' in o:
            continue
        oid = o.get('id')
        if oid and oid != 'BAD_SYMBOL':
            lines.append('#define %s %d' % (oid, i))
    for i, w in enumerate(d.get('warp_events', [])):
        wid = w.get('id')
        if wid and wid != 'BAD_SYMBOL':
            lines.append('#define %s %d' % (wid, i))
    write('res/field/maps/locals/%s.h' % stem, '\n'.join(lines) + '\n')

rng = open(os.path.join(src, 'include/constants/field/script_ranges.h'), encoding='utf-8').read()
offs = {m.group(1): int(m.group(2), 0) for m in re.finditer(r'#define (SCRIPT_ID_OFFSET_\w+)\s+(\w+)', rng)}
seen = set()
for m in re.finditer(r'Entry\((SCRIPT_ID_OFFSET_\w+),\s*(scripts_\w+),', rng):
    off, f = offs[m.group(1)], m.group(2)
    if f in seen:
        continue
    seen.add(f)
    path = os.path.join(src, 'res/field/scripts', f[len('scripts_'):] + '.s')
    g = 'POKEPLATINUM_GLOBAL_SCRIPT_LABELS_' + f[len('scripts_'):].upper() + '_H'
    lines = ['#ifndef ' + g, '#define ' + g, '']
    i = 0
    for line in open(path, encoding='utf-8'):
        if re.match(r'^\s*ScriptEntryEnd\b', line):
            break
        mm = re.match(r'^\s*ScriptEntry\s+(\w+)', line)
        if mm:
            lines.append('#define %s %d' % (mm.group(1), i + off))
            i += 1
    lines += ['', '#endif // ' + g, '']
    write('res/field/maps/%s.h' % f, '\n'.join(lines))

snd = json.load(open(os.path.join(src, 'res/sound/pl_sound_data.json'), encoding='utf-8'))
lines = ['#ifndef PL_SOUND_DATA_NAIX', '#define PL_SOUND_DATA_NAIX', '']
for key in ('seqInfo', 'seqarcInfo', 'bankInfo', 'wavarcInfo'):
    seen = {}
    for i, e in enumerate(snd.get(key, [])):
        fn = e.get('fileName')
        if not fn:
            continue
        n = seen.get(fn, 0)
        seen[fn] = n + 1
        base = re.sub(r'\W', '_', fn)
        name = base if n == 0 else '%s_%d' % (base, n)
        lines.append('#define %s %d' % (name, i))
lines += ['', '#endif', '']
write('res/sound/pl_sound_data.naix', '\n'.join(lines))
print('headers written to', out)
