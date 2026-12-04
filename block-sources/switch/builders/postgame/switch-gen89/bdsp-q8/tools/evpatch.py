"""Lossless BDSP ev_script patcher (is2l bdsp-q8).

Works directly on the ev_script AssetBundle typetrees (Scripts[].Label/Commands[].Arg[], StrList), so every
command it does not touch stays byte-for-byte what it was. Command, work, flag and sysflag numbers come from
the game's own enums in the IL2CPP dump (EvCmdID.NAME, EvWork.WORK_INDEX/FLAG_INDEX/SYSFLAG_INDEX).

Text syntax (same as ev-as / ev_parse output):  _CMD(arg, ...)
  123 / 1.5      -> Value (float32 bits)        @NAME / @123 -> Work
  #NAME / #123   -> Flag                        $NAME / $123 -> SysFlag
  'text'         -> String (StrList index; appended when new)
"""
import re, struct

DUMP = '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89/bdsp-q8/il2cpp/bd/dump.cs'
_E = {}


def enums():
    if _E: return _E
    src = open(DUMP, encoding='utf-8', errors='replace').read()
    for key, rx in (('cmd', r'public const EvCmdID\.NAME (\w+) = (-?\d+);'),
                    ('work', r'public const EvWork\.WORK_INDEX (\w+) = (\d+);'),
                    ('flag', r'public const EvWork\.FLAG_INDEX (\w+) = (\d+);'),
                    ('sys', r'public const EvWork\.SYSFLAG_INDEX (\w+) = (\d+);')):
        d = {}
        for m in re.finditer(rx, src):
            d.setdefault(m.group(1), int(m.group(2)))
        _E[key] = d
        _E[key + '_r'] = {}
        for k, v in d.items():
            _E[key + '_r'].setdefault(v, k)
    return _E


def fbits(v):
    return struct.unpack('<i', struct.pack('<f', float(v)))[0]


def bitsf(i):
    return struct.unpack('<f', struct.pack('<i', int(i)))[0]


class Script:
    """One ev_script MonoBehaviour (one .ev file)."""

    def __init__(self, tree):
        self.t = tree

    # ---- text <-> command ----
    def fmt_arg(self, a):
        E = enums(); ty, d = int(a['argType']), int(a['data'])
        if ty == 1:
            f = bitsf(d)
            return str(int(f)) if f == int(f) else '%f' % f
        if ty == 2: return '@' + E['work_r'].get(d, str(d))
        if ty == 3: return '#' + E['flag_r'].get(d, str(d))
        if ty == 4: return '$' + E['sys_r'].get(d, str(d))
        if ty == 5: return "'%s'" % self.t['StrList'][d]
        return '?%d:%d' % (ty, d)

    def fmt(self, c):
        A = c['Arg']
        if not A: return '<empty>'
        name = enums()['cmd_r'].get(int(A[0]['data']), '_CMD_%d' % int(A[0]['data']))
        return '%s(%s)' % (name, ', '.join(self.fmt_arg(a) for a in A[1:]))

    def str_index(self, s):
        L = self.t['StrList']
        if s in L: return L.index(s)
        L.append(s); return len(L) - 1

    def parse_arg(self, s):
        E = enums(); s = s.strip()
        if s[0] == "'": return {'argType': 5, 'data': self.str_index(s[1:-1])}
        for ch, ty, key in (('@', 2, 'work'), ('#', 3, 'flag'), ('$', 4, 'sys')):
            if s[0] == ch:
                n = s[1:]
                return {'argType': ty, 'data': int(n) if n.isdigit() else E[key][n]}
        return {'argType': 1, 'data': fbits(s)}

    def cmd(self, text):
        m = re.fullmatch(r'\s*(_\w+)\((.*)\)\s*', text)
        if not m: raise ValueError('bad command: ' + text)
        cid = enums()['cmd'][m.group(1)]
        args = [{'argType': 0, 'data': cid}]
        raw = m.group(2).strip()
        if raw:
            for part in re.findall(r"'[^']*'|[^,]+", raw):
                if part.strip(): args.append(self.parse_arg(part))
        return {'Arg': args}

    def cmds(self, block):
        return [self.cmd(l) for l in block.strip().splitlines() if l.strip() and not l.strip().startswith(';')]

    # ---- labels ----
    def labels(self):
        return [s['Label'] for s in self.t['Scripts']]

    def label(self, name):
        for s in self.t['Scripts']:
            if s['Label'] == name: return s
        raise KeyError(name)

    def listing(self, name):
        return [self.fmt(c) for c in self.label(name)['Commands']]

    def find(self, name, text, nth=0):
        hits = [i for i, l in enumerate(self.listing(name)) if l == text]
        if len(hits) <= nth: raise KeyError('%s: no "%s" (#%d); have:\n  %s' % (name, text, nth, '\n  '.join(self.listing(name))))
        return hits[nth]

    def find_all(self, text):
        return [(s['Label'], i) for s in self.t['Scripts'] for i, c in enumerate(s['Commands']) if self.fmt(c) == text]

    def add_label(self, name, block):
        if name in self.labels(): raise ValueError('label exists: ' + name)
        self.str_index(name)
        self.t['Scripts'].append({'Label': name, 'Commands': self.cmds(block)})

    def replace(self, name, text, block, nth=0):
        i = self.find(name, text, nth); C = self.label(name)['Commands']
        C[i:i + 1] = self.cmds(block)

    def insert_before(self, name, text, block, nth=0):
        i = self.find(name, text, nth); C = self.label(name)['Commands']
        C[i:i] = self.cmds(block)

    def insert_after(self, name, text, block, nth=0):
        i = self.find(name, text, nth); C = self.label(name)['Commands']
        C[i + 1:i + 1] = self.cmds(block)

    def delete(self, name, text, nth=0):
        i = self.find(name, text, nth); del self.label(name)['Commands'][i]


class Bundle:
    """ev_script bundle: Script objects by name, saved back with every untouched object unchanged."""

    def __init__(self, path):
        import UnityPy
        self.env = UnityPy.load(path); self.objs = {}; self.trees = {}
        for o in self.env.objects:
            if o.type.name != 'MonoBehaviour': continue
            d = o.read()
            self.objs[d.name] = o

    def script(self, name):
        if name not in self.trees:
            self.trees[name] = Script(self.objs[name].read_typetree())
        return self.trees[name]

    def save(self, out):
        for n, s in self.trees.items():
            self.objs[n].save_typetree(s.t)
        open(out, 'wb').write(self.env.file.save(packer='original'))
