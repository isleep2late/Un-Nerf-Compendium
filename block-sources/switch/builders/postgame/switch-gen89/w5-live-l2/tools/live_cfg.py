"""live_cfg.py - per-game facts for the LIVE sub-switch (lane W5-switch-native). UNTESTED DRAFT.
Addresses are decompressed main image offsets. Sword, Brilliant Diamond and Let's Go Pikachu are the reference
images; Shield / Shining Pearl / Let's Go Eevee sites are found by signature (Sword->Shield, Pikachu->Eevee) or by
IL2CPP method + offset (BD->SP) and every relocated word is checked."""
import os, sys, json, struct, re
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))        # w5-live
SG = os.path.dirname(W)                                                # switch-gen89
LGDIR = '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch/livegen-q14'
OUTJ = '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch/out'
sys.path.insert(0, os.path.join(SG, 'caps', 'tools'))
import nso as NSO, reloc as RELOC

# subsdk9 module layout (tools/mknso.py)
TEXT_SIZE = 0x8000
RO_OFF, DATA_OFF = 0x8000, 0x9000
BLOB_OFF = 0x40          # blob (is2l_dispatch first) starts here in the module text
MODULE_SIZE = 0xA000

N_TEAMS, N_TIERS = 8, 5  # trainers per leader = tiers x teams (q7blocks / bdsp-q8 / lgpe-q8 layout)

GAMES = {
    'sword':  dict(fam='swsh', ref=None, main=f'{SG}/extract/sword/exefs/main', table='sword', rm='sword',
                   tid='0100ABF008968000', rm_first=437, retail_ids=None),
    'shield': dict(fam='swsh', ref='sword', main=f'{SG}/extract/shield/exefs/main', table='shield', rm='shield',
                   tid='01008DB008C2C000', rm_first=437),
    'bd':     dict(fam='bdsp', ref=None, main=f'{SG}/bdsp-q8/extract/bd/exefs/main', table='brilliantdiamond',
                   rm='brilliantdiamond', tid='0100000011D90000', rm_first=708),
    'sp':     dict(fam='bdsp', ref='bd', main=f'{SG}/bdsp-q8/extract/sp/exefs/main', table='shiningpearl',
                   rm='shiningpearl', tid='010018E011D92000', rm_first=708),
    'lgp':    dict(fam='lgpe', ref=None, main=f'{SG}/extract/lgp/exefs/main', table='letsgopikachu',
                   rm='letsgopikachu', tid='010003F003A34000', rm_first=602),
    'lge':    dict(fam='lgpe', ref='lgp', main=f'{SG}/extract/lge/exefs/main', table='letsgoeevee',
                   rm='letsgoeevee', tid='0100187003A36000', rm_first=602),
}

# hooks: (name, site, phase note). site holds "bl F"; the hook replaces it with "bl stub_i".
REF = {
    'sword': dict(
        hooks=[('REMATCH', 0x1521A84), ('TOWER', 0xE48948), ('KUMITE_A', 0x146878C), ('KUMITE_B', 0x14687BC)],
        clamp=(0x1522BD0, 'cmp w0, #0x1b4'),          # trainer id > 436 -> 1 (pre-existing REMATCH bug)
        rng=dict(fn=0x1471BB0),                        # GetPublicRand native: GOT -> global -> +off -> xoroshiro state
        kumite=dict(root=0x580, pool_b=0x4F8, pool_e=0x500, cursor=0x528),
        place=dict(common=0x1900F18, stubs=[0x1900F18]),  # padding after LEVEL255's cave (0x1900E50+200)
    ),
    'bd': dict(
        hooks=[('REMATCH', 0x2CC1BA0), ('TOWER0', 0x2CB7578), ('TOWER1', 0x2CB7630), ('TOWER2', 0x2CB76E8),
               ('TOWER3', 0x2CB7868)],
        methods={0x2CC1B20: 'EncountTrainerPokeDataMake', 0x2CB7340: 'CreatePokeParty', 0x24A00A0: 'GetValue'},
        rng=dict(call=0x24A00A0),                      # Pml.Local.Random.GetValue()
        place=dict(common=0x2CF6C00, stubs=[0x2CF6C00]),
    ),
    'lgp': dict(
        hooks=[('REMATCH', 0xB0EDA0)],
        clamp=(0x1D9210, 'cmp w0, #0x259'),           # trainer id > 601 -> 1 (pre-existing REMATCH bug)
        rng=dict(fn=0x1A9E10),
        place=dict(common=0xD32E00, stubs=[0xD32E00]),
    ),
}
# Shield: Sword's padding after LEVEL255 (0x1900EE0+200 = 0x1900FA8) has only 24 + 20 bytes before/after the
# FACILITY255 routine at 0x1900FC0, so "common" goes into the one function in Shield's main that nothing references
# (0x97A360, a 100-byte static-destructor-shaped routine + 12 bytes of nop padding; tools/deadscan.py) and the
# four 8-byte stubs go into the padding.
SHIELD_PLACE = dict(common=0x97A360, common_max=0x97A3D0, stubs=[0x1900FA8, 0x1900FA8 + 8, 0x1900FA8 + 16, 0x1900FEC])


def leaders_themes(game):
    """rm_theme[k] (game type id, 0xFF mixed) in each block's own leader order."""
    g = GAMES[game]
    d = json.load(open(os.path.join(OUTJ, g['rm'] + '.json')))
    if g['fam'] == 'swsh':
        sys.path.insert(0, os.path.join(SG, 'q7blocks', 'src'))
        ids = ['milo', 'nessa', 'kabu', 'bea', 'allister', 'opal', 'gordie', 'melony', 'piers', 'raihan', 'marnie',
               'bede', 'hop', 'champion']
        ls = [l for l in d['leaders'] if l['key'] in ids]
    elif g['fam'] == 'lgpe':
        src = open(os.path.join(SG, 'lgpe-q8', 'src', 'lgpe_blocks.py')).read()
        m = re.search(r'RETAIL_IDS = \{(.*?)\}', src, re.S)
        keys = re.findall(r"'(\w+)':", m.group(1))
        ls = [l for l in d['leaders'] if l['key'] in keys]
    else:
        order = ['roark', 'gardenia', 'maylene', 'crasher_wake', 'fantina', 'byron', 'candice', 'volkner', 'aaron',
                 'bertha', 'flint', 'lucian', 'champion']
        byk = {l['key']: l for l in d['leaders']}
        ls = [byk[k] for k in order]
    th = [0xFF if l['theme_types'] == 'mixed' else l['theme_types'][0]['id'] for l in ls]
    return [l['key'] for l in ls], th


def load(game):
    img, segs, bid = NSO.load(GAMES[game]['main'])
    te = segs[0][0] + segs[0][1]
    return bytes(img), te, bid


def bl_target(img, a):
    w = struct.unpack_from('<I', img, a)[0]
    assert w >> 26 == 0x25, (hex(a), hex(w))
    off = w & 0x3FFFFFF
    if off & 0x2000000: off -= 0x4000000
    return a + off * 4
