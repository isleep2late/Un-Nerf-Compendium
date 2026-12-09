import os, re, json, shutil, subprocess, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TRDIR = 'romfs/bin/trainer'
REMATCH_RE = re.compile(r'^trainer(0[123])_(1[1-9]|20)$|^trainer(3[0-8])_(0[1-5])$')
TEAMS_RE = re.compile(r'^trainer\d\d_\w+$')
LADDER = [100, 150, 200, 250, 255]
TEAMS_LEVEL = 255
LATR = os.environ.get('LATR', '/home/gyarados/AI/is2l-cloud/results-logs/v106/la-work/latr-build/latr.dll')


def latr(*args):
    env = dict(os.environ, DOTNET_ROOT=os.path.expanduser('~/.dotnet'), DOTNET_CLI_TELEMETRY_OPTOUT='1')
    subprocess.run([os.path.expanduser('~/.dotnet/dotnet'), LATR] + list(args), check=True, env=env, stdout=subprocess.DEVNULL)


def pool():
    return json.load(open(os.path.join(HERE, 'pool64.json')))['teams']


def step(name):
    m = REMATCH_RE.match(name)
    return int(m.group(2)) - 10 if m.group(1) else int(m.group(4))


def pick(names, blocks):
    out = {}
    for n in names:
        if 'REMATCH' in blocks and REMATCH_RE.match(n):
            out[n] = ('REMATCH', LADDER[min(step(n), len(LADDER)) - 1])
        elif 'TEAMS' in blocks and TEAMS_RE.match(n) and not REMATCH_RE.match(n):
            out[n] = ('TEAMS', TEAMS_LEVEL)
    return out


def member(m, level):
    mv = (m['moves'] + [0, 0, 0, 0])[:4]
    g = m['gv']
    r = {'Species': m['species'], 'Form': m['form'], 'Level': level, 'Nature': m['nature'], 'Gender': 0,
         'GVHP': g['hp'], 'GVATK': g['atk'], 'GVDEF': g['def'], 'GVSPE': g['spe'], 'GVSPA': g['spa'], 'GVSPD': g['spd'],
         'Shiny': False, 'IsOybn': False}
    for i, x in enumerate(mv):
        r['Move%02d' % (i + 1)] = {'Move': x, 'Mastered': x != 0}
    return r


def build(ext, blocks):
    src = os.path.join(ext, TRDIR)
    names = sorted(f[7:-4] for f in os.listdir(src) if f.startswith('trdata_') and f.endswith('.bin'))
    sel = pick(names, blocks)
    if not sel:
        return {}, {}
    P = pool()
    tmp = tempfile.mkdtemp(prefix='pla-teams-')
    try:
        a, j, b = (os.path.join(tmp, x) for x in ('in', 'json', 'out'))
        os.makedirs(a)
        for n in sel:
            shutil.copyfile(os.path.join(src, f'trdata_{n}.bin'), os.path.join(a, f'trdata_{n}.bin'))
        latr('dumpdir', 'la-trdata', a, j)
        notes = {}
        for i, n in enumerate(sorted(sel)):
            blk, lv = sel[n]
            p = os.path.join(j, f'trdata_{n}.json')
            t = json.load(open(p))
            t.pop('TeamSummary', None)
            k = (i * 37 + (11 if blk == 'REMATCH' else 0)) % len(P)
            t['Team'] = [member(m, lv) for m in P[k]]
            json.dump(t, open(p, 'w'))
            notes[n] = {'block': blk, 'level': lv, 'pool_team': k, 'species': [m['species'] for m in P[k]]}
        latr('builddir', 'la-trdata', j, b)
        files = {}
        for n in sel:
            files[f'{TRDIR}/trdata_{n}.bin'] = (sel[n][0], open(os.path.join(b, f'trdata_{n}.bin'), 'rb').read())
        return files, notes
    finally:
        shutil.rmtree(tmp)
