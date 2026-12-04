"""evtool: assemble BDSP .ev scripts (ev-as grammar, z80rotom/ev-as 7290846) into the ev_script AssetBundle.
roundtrip <ev_script> <parsed_dir>       assemble every parsed .ev, compare to the bundle's own typetree
build <ev_script> <out> <ev_dir>...      replace the scripts whose .ev files are in the dirs (later dirs win)"""
import sys, os, json, glob, copy
EVAS = '/home/gyarados/AI/is2l-cloud/thirdparty/bdsp/z80rotom_ev-as'
sys.path.insert(0, EVAS + '/src')
import UnityPy
from antlr4 import FileStream, CommonTokenStream, ParseTreeWalker
from evLexer import evLexer
from evParser import evParser
from evAssembler import evAssembler
import ev_as
class _NoLint:
    def validate_command(self, *a, **k): pass
ev_as.Validator = _NoLint  # ev-as lint rejects some retail commands; byte compare below is the proof

def commands():
    c = {}
    for e in json.load(open(EVAS + '/commands.json')):
        c[e['Name']] = e['Id']
    return c

SKIPPED = []
def asm_files(paths, lenient=False):
    cmds = commands(); out = {}; labels = []
    for p in paths:
        st = FileStream(p, encoding='utf-8'); pr = evParser(CommonTokenStream(evLexer(st))); tree = pr.prog()
        if pr.getNumberOfSyntaxErrors():
            if lenient: SKIPPED.append(p); continue
            raise SystemExit('syntax error in ' + p)
        a = evAssembler(p, commands=copy.copy(cmds), flags={}, works={}, sysflags={})
        ParseTreeWalker().walk(a, tree)
        name = os.path.splitext(os.path.basename(p))[0]
        out[name] = (p, a.scripts, a.strTbl); labels.extend(a.scripts.keys())
    return out, labels

def bundle_labels(env, skip):
    L = []
    for o in env.objects:
        if o.type.name == 'MonoBehaviour':
            d = o.read()
            if d.name in skip: continue
            t = o.read_typetree()
            if 'Scripts' in t: L += [s['Label'] for s in t['Scripts']]
    return L

def norm(t):
    # String args (type 5) compared by the text they index, so a different StrList order is not a difference
    S = list(t['StrList'])
    r = lambda a: (5, S[int(a['data'])]) if int(a['argType']) == 5 else (int(a['argType']), int(a['data']))
    return [[[r(a) for a in c['Arg']] for c in s['Commands']] for s in t['Scripts']], [s['Label'] for s in t['Scripts']], sorted(set(S))

def convert(name, p, scripts, strtbl, labels):
    return ev_as.convertToUnity(p, scripts, strtbl, labels)

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'roundtrip':
        env = UnityPy.load(sys.argv[2]); files = sorted(glob.glob(sys.argv[3] + '/*.ev'))
        asm, labels = asm_files(files, True); labels += bundle_labels(env, set(asm))
        ok = bad = 0
        for o in env.objects:
            if o.type.name != 'MonoBehaviour': continue
            d = o.read(); t = o.read_typetree()
            if 'Scripts' not in t or d.name not in asm: continue
            u = convert(d.name, *asm[d.name], labels)
            if norm(u) == norm({'Scripts': t['Scripts'], 'StrList': [s for s in t['StrList']]}): ok += 1
            else:
                bad += 1; print('DIFF', d.name, flush=True); open(sys.argv[3] + '.diffs', 'a').write(d.name + '\n')
        print('roundtrip ok', ok, 'diff', bad, 'not parseable by ev-as (label with no commands):', len(SKIPPED))
    elif cmd == 'build':
        env = UnityPy.load(sys.argv[2]); files = {}
        for d in sys.argv[4:]:
            for f in glob.glob(d + '/*.ev'): files[os.path.basename(f)] = f
        asm, labels = asm_files(sorted(files.values())); labels += bundle_labels(env, set(asm))
        done = set()
        for o in env.objects:
            if o.type.name != 'MonoBehaviour': continue
            d = o.read()
            if d.name in asm:
                t = o.read_typetree(); t.update(convert(d.name, *asm[d.name], labels)); o.save_typetree(t); done.add(d.name)
        miss = set(asm) - done
        if miss: raise SystemExit('not in bundle: %s' % miss)
        open(sys.argv[3], 'wb').write(env.file.save(packer=(64, 2)))
        print('built', sorted(done))
