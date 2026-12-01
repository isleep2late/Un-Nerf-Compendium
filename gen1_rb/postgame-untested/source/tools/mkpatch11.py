import sys, json, hashlib, zlib, os, shutil
sys.path.insert(0, '/path/to/AI/is2l-cloud/v103/hack-unnerf/tools')
import romio, bps
W = '/path/to/AI/is2l-cloud/unc-gbjp/work/oak/en-rby/'
B = W + 'b11/'
O = B + 'out/'
os.makedirs(O + 'bps', exist_ok=True)
os.makedirs(O + 'roms', exist_ok=True)
info = json.load(open(W + 'out/info.json'))
names = {'Red': 'Pokemon - Red Version (USA, Europe) (SGB Enhanced) [Un-Nerf].gb', 'Blue': 'Pokemon - Blue Version (USA, Europe) (SGB Enhanced) [Un-Nerf].gb', 'Yellow': 'Pokemon - Yellow Version - Special Pikachu Edition (USA, Europe) (CGB+SGB Enhanced) [Un-Nerf].gb'}
for g, base, new in (('Red', 'base/pokered.gbc', 'pokered/pokered.gbc'), ('Blue', 'base/pokeblue.gbc', 'pokered/pokeblue.gbc'), ('Yellow', 'base/pokeyellow.gbc', 'pokeyellow/pokeyellow.gbc')):
    a = open(W + base, 'rb').read(); b = open(B + new, 'rb').read(); i = info[g]
    assert hashlib.sha1(a).hexdigest() == i['base_sha1']
    ips = romio.ips_make(a, b); bp = romio.bps_make(a, b)
    assert bytes(romio.ips_apply(a, ips)) == b and bytes((lambda r: r[0] if isinstance(r, tuple) else r)(bps.apply(a, bp))) == b
    open(O + '%s_UnNerf.ips' % g, 'wb').write(ips); open(O + 'bps/%s_UnNerf.bps' % g, 'wb').write(bp)
    shutil.copyfile(B + new, O + 'roms/' + names[g])
    recs = 0; p = 5
    while ips[p:p + 3] != b'EOF':
        n = int.from_bytes(ips[p + 3:p + 5], 'big'); p += 5 + (n if n else 3); recs += 1
    i.update(out_sha1=hashlib.sha1(b).hexdigest(), out_crc='%08x' % zlib.crc32(b), ips=len(ips), bps=len(bp), recs=recs, changed=sum(x != y for x, y in zip(a, b)), ips256=hashlib.sha256(ips).hexdigest(), bps256=hashlib.sha256(bp).hexdigest(), ips_sha1=hashlib.sha1(ips).hexdigest(), bps_sha1=hashlib.sha1(bp).hexdigest())
    print(g, i['out_sha1'][:12], i['out_crc'], 'ips', i['ips'], i['ips_sha1'][:12], 'bps', i['bps'], i['bps_sha1'][:12], 'recs', recs, 'changed', i['changed'])
json.dump(info, open(O + 'info.json', 'w'), indent=1)
