import os, re, sys

ONE_TMS = {
    'TM_DYNAMICPUNCH', 'TM_CURSE', 'TM_ROLLOUT', 'TM_ROAR', 'TM_TOXIC', 'TM_ZAP_CANNON',
    'TM_SWEET_SCENT', 'TM_SNORE', 'TM_ICY_WIND', 'TM_GIGA_DRAIN', 'TM_ENDURE', 'TM_SOLARBEAM',
    'TM_IRON_TAIL', 'TM_DRAGONBREATH', 'TM_EARTHQUAKE', 'TM_DIG', 'TM_SHADOW_BALL', 'TM_MUD_SLAP',
    'TM_SWAGGER', 'TM_SLEEP_TALK', 'TM_SLUDGE_BOMB', 'TM_SWIFT', 'TM_DEFENSE_CURL', 'TM_DREAM_EATER',
    'TM_DETECT', 'TM_REST', 'TM_ATTRACT', 'TM_THIEF', 'TM_STEEL_WING', 'TM_FURY_CUTTER',
    'TM_NIGHTMARE', 'TM_PSYCH_UP',
}
EXTRA_ITEMS = {'HP_UP', 'PROTEIN', 'IRON', 'CARBOS', 'CALCIUM', 'RARE_CANDY', 'PP_UP', 'PP_MAX'}

GIFTS = [
    ('CianwoodGym', 'EVENT_GOT_TM01_DYNAMICPUNCH'),
    ('CeladonMansionRoofHouse', 'EVENT_GOT_TM03_CURSE'),
    ('Route32', 'EVENT_GOT_TM05_ROAR'),
    ('FuchsiaGym', 'EVENT_GOT_TM06_TOXIC'),
    ('PowerPlant', 'EVENT_GOT_TM07_ZAP_CANNON'),
    ('Route34IlexForestGate', 'EVENT_GOT_TM12_SWEET_SCENT'),
    ('Route39Farmhouse', 'EVENT_GOT_TM13_SNORE_FROM_MOOMOO_FARM'),
    ('MahoganyGym', 'EVENT_GOT_TM16_ICY_WIND'),
    ('CeladonGym', 'EVENT_GOT_TM19_GIGA_DRAIN'),
    ('OlivineGym', 'EVENT_GOT_TM23_IRON_TAIL'),
    ('BlackthornGym1F', 'EVENT_GOT_TM24_DRAGONBREATH'),
    ('EcruteakGym', 'EVENT_GOT_TM30_SHADOW_BALL'),
    ('VioletGym', 'EVENT_GOT_TM31_MUD_SLAP'),
    ('Route43Gate', 'EVENT_GOT_TM36_SLUDGE_BOMB'),
    ('ViridianCity', 'EVENT_GOT_TM42_DREAM_EATER'),
    ('GoldenrodGym', 'EVENT_GOT_TM45_ATTRACT'),
    ('Route28SteelWingHouse', 'EVENT_GOT_TM47_STEEL_WING'),
    ('AzaleaGym', 'EVENT_GOT_TM49_FURY_CUTTER'),
    ('ElmsLab', 'EVENT_GOT_MASTER_BALL_FROM_ELM'),
]

STATICS = [
    ('WhirlIslandLugiaChamber', 'EVENT_FOUGHT_LUGIA'),
    ('TinTowerRoof', 'EVENT_FOUGHT_HO_OH'),
    ('VermilionCity', 'EVENT_VERMILION_CITY_SNORLAX'),
    ('LakeOfRage', 'EVENT_LAKE_OF_RAGE_RED_GYARADOS'),
]


def map_names(root):
    consts = []
    for line in open(os.path.join(root, 'constants/map_constants.asm')):
        m = re.match(r'\s*map_const\s+(\w+)', line)
        if m:
            consts.append(m.group(1))
    names = []
    for line in open(os.path.join(root, 'data/maps/maps.asm')):
        m = re.match(r'\s*map\s+(\w+)\s*,', line)
        if m:
            names.append(m.group(1))
    assert len(consts) == len(names), (len(consts), len(names))
    return dict(zip(names, consts))


def scan(root, mp):
    rows = []
    mdir = os.path.join(root, 'maps')
    for fn in sorted(os.listdir(mdir)):
        if not fn.endswith('.asm'):
            continue
        name = fn[:-4]
        if name not in mp:
            continue
        text = open(os.path.join(mdir, fn)).read()
        labels = {}
        cur = None
        for line in text.splitlines():
            m = re.match(r'^(\w+):', line)
            if m:
                cur = m.group(1)
                continue
            s = line.strip()
            m = re.match(r'itemball\s+(\w+)', s)
            if m and cur:
                labels[cur] = ('ball', m.group(1), None)
            m = re.match(r'hiddenitem\s+(\w+)\s*,\s*(\w+)', s)
            if m and cur:
                labels[cur] = ('hidden', m.group(1), m.group(2))
        for line in text.splitlines():
            s = line.strip()
            if s.startswith('object_event') and 'OBJECTTYPE_ITEMBALL' in s:
                parts = [p.strip() for p in s[len('object_event'):].split(',')]
                script, flag = parts[-2], parts[-1]
                if script in labels and labels[script][0] == 'ball':
                    item = labels[script][1]
                    if item in ONE_TMS or item in EXTRA_ITEMS:
                        rows.append((mp[name], flag, item, 'ball'))
            if s.startswith('bg_event') and 'BGEVENT_ITEM' in s:
                parts = [p.strip() for p in s[len('bg_event'):].split(',')]
                script = parts[-1]
                if script in labels and labels[script][0] == 'hidden':
                    item = labels[script][1]
                    if item in ONE_TMS or item in EXTRA_ITEMS:
                        rows.append((mp[name], labels[script][2], item, 'hidden'))
    return rows


def main(root, out, celebi_gs):
    mp = map_names(root)
    flags = set(re.findall(r'const (EVENT_\w+)', open(os.path.join(root, 'constants/event_flags.asm')).read()))
    rows = scan(root, mp)
    for name, flag in GIFTS + STATICS:
        if name in mp and flag in flags:
            rows.append((mp[name], flag, '-', 'gift' if (name, flag) in GIFTS else 'static'))
    seen = set()
    lines = ['UnNerfRegenTable:']
    for const, flag, item, kind in rows:
        if (const, flag) in seen or flag in ('-1', '0'):
            continue
        seen.add((const, flag))
        lines.append('\tmap_id %s' % const)
        lines.append('\tdw %s' % flag)
    lines.append('\tdb -1')
    open(out, 'w').write('\n'.join(lines) + '\n')
    for r in rows:
        print('\t'.join(r))
    print('rows', len(seen), file=sys.stderr)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], len(sys.argv) > 3)
