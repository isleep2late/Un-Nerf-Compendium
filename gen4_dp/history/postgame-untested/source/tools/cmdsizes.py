#!/usr/bin/env python3
import re, os, sys, json, glob

R = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', 'pokediamond')
tbl = open(os.path.join(R, 'arm9/asm/unk_02038C78.s')).read().split('gScriptCmdTable:')[1]
names = []
for line in tbl.splitlines()[1:]:
    m = re.match(r'\s*\.word (\w+)', line)
    if not m:
        break
    names.append(m.group(1))

csrc = {}
for f in glob.glob(os.path.join(R, 'arm9/src/*.c')):
    t = open(f, errors='replace').read()
    for m in re.finditer(r'\n(?:THUMB_FUNC\s+)?(?:static\s+)?(?:BOOL|u32|bool32|u8|BOOL32)\s+(ScrCmd_\w+)\s*\([^)]*\)[^\n{;]*\n?\s*\{', t):
        start = m.end()
        end = t.find('\n}', start)
        csrc[m.group(1)] = t[start:end]
asrc = {}
for f in glob.glob(os.path.join(R, 'arm9/asm/*.s')):
    t = open(f, errors='replace').read()
    parts = re.split(r'\n\s*(?:thumb|arm)_func_start (\w+)', t)
    for i in range(1, len(parts), 2):
        asrc[parts[i]] = parts[i + 1]

out = {}
for i, n in enumerate(names):
    sizes = []
    sure = True
    if n in csrc:
        body = re.sub(r'//[^\n]*', '', re.sub(r'/\*.*?\*/', '', csrc[n], flags=re.S))
        for m in re.finditer(r'ScriptReadByte|ScriptReadHalfword|ScriptGetVarPointer|ScriptGetVar|ScriptReadWord|ctx->scriptPtr|scriptPtr\s*\+', body):
            k = m.group(0)
            if k == 'ScriptReadByte':
                sizes.append(1)
            elif k == 'ScriptReadWord':
                sizes.append(4)
            elif k.startswith('ScriptRead') or k.startswith('ScriptGet'):
                sizes.append(2)
            else:
                sure = False
        if re.search(r'\b(if|switch|for|while)\b[^;{]*\{[^}]*ScriptRead', body):
            sure = False
        src = 'c'
    elif n in asrc:
        body = asrc[n]
        for m in re.finditer(r'bl (ScriptReadHalfword|ScriptReadWord)|ldr \w+, \[\w+, #0x8\]', body):
            if m.group(1) == 'ScriptReadHalfword':
                sizes.append(2)
            elif m.group(1) == 'ScriptReadWord':
                sizes.append(4)
            else:
                sure = False
        if re.search(r'jump table|\bb(eq|ne|hi|ls|lo|hs|lt|gt|le|ge|cc|cs)\b', body) and sizes:
            sure = False
        src = 'asm'
    else:
        src = 'none'
        sure = False
    out[i] = {'name': n, 'sizes': sizes, 'sure': sure, 'src': src}
json.dump(out, open(os.path.join(os.path.dirname(__file__), 'cmdsizes.json'), 'w'), indent=0)
print(len(names), 'commands;', sum(1 for v in out.values() if not v['sure']), 'unsure')
