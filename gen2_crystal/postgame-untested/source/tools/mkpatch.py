import hashlib, json, os, sys, zlib

sys.path.insert(0, '/path/to/AI/is2l-cloud/v103/hack-unnerf/tools')
import romio, bps

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(W, 'out')
os.makedirs(os.path.join(OUT, 'bps'), exist_ok=True)

GAMES = [
    ('Crystal', 'base/pokecrystal.gbc', 'pokecrystal/pokecrystal.gbc', 'f4cd194bdee0d04ca4eac29e09b8e4e9d818c133'),
    ('Crystal11', 'base/pokecrystal11.gbc', 'pokecrystal/pokecrystal11.gbc', 'f2f52230b536214ef7c9924f483392993e226cfb'),
    ('Gold', 'base/pokegold.gbc', 'pokegold/pokegold.gbc', None),
    ('Silver', 'base/pokesilver.gbc', 'pokegold/pokesilver.gbc', None),
]

info = {}
for name, base, new, want in GAMES:
    a = open(os.path.join(W, base), 'rb').read()
    b = open(os.path.join(W, new), 'rb').read()
    if want:
        assert hashlib.sha1(a).hexdigest() == want, name
    assert len(a) == len(b), name
    ips = romio.ips_make(a, b)
    bp = romio.bps_make(a, b)
    assert bytes(romio.ips_apply(a, ips)) == b
    r = bps.apply(a, bp)
    assert bytes(r[0] if isinstance(r, tuple) else r) == b
    open(os.path.join(OUT, '%s_UnNerf_Postgame.ips' % name), 'wb').write(ips)
    open(os.path.join(OUT, 'bps', '%s_UnNerf_Postgame.bps' % name), 'wb').write(bp)
    open(os.path.join(OUT, '%s_UnNerf_Postgame.gbc' % name), 'wb').write(b)
    info[name] = dict(base_sha1=hashlib.sha1(a).hexdigest(), out_sha1=hashlib.sha1(b).hexdigest(),
                      out_crc='%08x' % zlib.crc32(b), ips=len(ips), bps=len(bp),
                      changed=sum(x != y for x, y in zip(a, b)),
                      ips_sha1=hashlib.sha1(ips).hexdigest(), bps_sha1=hashlib.sha1(bp).hexdigest())
    print(name, info[name]['out_sha1'][:12], info[name]['ips'], info[name]['changed'])
json.dump(info, open(os.path.join(OUT, 'info.json'), 'w'), indent=1)
