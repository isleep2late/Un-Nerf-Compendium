import json, hashlib, os
W = '/path/to/AI/is2l-cloud/unc-gbjp/work/spaceworld'
P = W + '/postgame'
R = P + '/out/roms'
save = json.load(open(W + '/out/tests/patch_jobs.json'))
built = {
    'Pokemon Gold - Space World 1997 demo (Japan) [Save].gb': ('jp/pokegold-spaceworld-debug-correctheader.gb', 'Pokemon Gold - Space World 1997 demo (Japan) [Save] [Un-Nerf].gb'),
    'Pokemon Silver - Space World 1997 demo (Japan) [Save].gb': ('jp/pokesilver-spaceworld-debug-correctheader.gb', 'Pokemon Silver - Space World 1997 demo (Japan) [Save] [Un-Nerf].gb'),
    'Pokemon Gold - Space World 1997 demo (Japan) (non-debug build) [Save].gb': ('jp/pokegold-spaceworld-correctheader.gb', 'Pokemon Gold - Space World 1997 demo (Japan) (non-debug build) [Save] [Un-Nerf].gb'),
    'Pokemon Silver - Space World 1997 demo (Japan) (non-debug build) [Save].gb': ('jp/pokesilver-spaceworld-correctheader.gb', 'Pokemon Silver - Space World 1997 demo (Japan) (non-debug build) [Save] [Un-Nerf].gb'),
    'Pokemon Gold - Space World 1997 demo (English) [pokegold-spaceworld-en f4abc3d] [Save].gb': ('en/pokegold-spaceworld-correctheader.gb', 'Pokemon Gold - Space World 1997 demo (English) [pokegold-spaceworld-en f4abc3d] [Save] [Un-Nerf].gb'),
}
os.makedirs(R, exist_ok=True)
for k, (src, dst) in built.items():
    b = open(os.path.join(P, src), 'rb').read()
    open(os.path.join(R, dst), 'wb').write(b)
jobs = []
for j in save:
    base = os.path.basename(j['output'])
    jobs.append({'name': j['name'].replace('_Save', '_Save_UnNerf'), 'input': j['input'], 'input_sha1': j['input_sha1'], 'output': os.path.join(R, built[base][1])})
for base, (src, dst) in built.items():
    sp = W + '/out/roms/' + base
    name = {'Pokemon Gold - Space World 1997 demo (Japan) [Save].gb': 'SpaceWorldGold_UnNerf_OnSave',
            'Pokemon Silver - Space World 1997 demo (Japan) [Save].gb': 'SpaceWorldSilver_UnNerf_OnSave',
            'Pokemon Gold - Space World 1997 demo (Japan) (non-debug build) [Save].gb': 'SpaceWorldGold_NonDebug_UnNerf_OnSave',
            'Pokemon Silver - Space World 1997 demo (Japan) (non-debug build) [Save].gb': 'SpaceWorldSilver_NonDebug_UnNerf_OnSave',
            'Pokemon Gold - Space World 1997 demo (English) [pokegold-spaceworld-en f4abc3d] [Save].gb': 'SpaceWorldGold_English_UnNerf_OnSave'}[base]
    jobs.append({'name': name, 'input': sp, 'input_sha1': hashlib.sha1(open(sp, 'rb').read()).hexdigest(), 'output': os.path.join(R, dst)})
os.makedirs(P + '/out/patches', exist_ok=True)
json.dump(jobs, open(P + '/out/patch_jobs.json', 'w'), indent=1)
print(len(jobs), 'jobs')
