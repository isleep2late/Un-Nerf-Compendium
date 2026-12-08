#!/usr/bin/env python3
import json
import os
import re
import sys

tree = os.path.abspath(sys.argv[1])
code = len(sys.argv) > 2 and sys.argv[2] == '--code'

FLAGS = {'SPECIES_TURTWIG': 'FLAG_UNUSED_0x0169', 'SPECIES_CHIMCHAR': 'FLAG_UNUSED_0x016A', 'SPECIES_PIPLUP': 'FLAG_UNUSED_0x016B'}


def rd(p):
    with open(os.path.join(tree, p), encoding='utf-8') as f:
        return f.read()


def wr(p, s):
    with open(os.path.join(tree, p), 'w', encoding='utf-8') as f:
        f.write(s)


def once(s, old, new, what):
    if s.count(old) != 1:
        raise SystemExit('%s: expected exactly one match, found %d' % (what, s.count(old)))
    return s.replace(old, new)


log = []

vf = rd('generated/vars_flags.txt')
for f in FLAGS.values():
    if not re.search(r'^%s$' % f, vf, re.M):
        raise SystemExit('flag %s not in vars_flags.txt' % f)
used = re.findall(r'FLAG_UNUSED_0x016[9AB]', ''.join(
    open(os.path.join(dp, fn), encoding='utf-8').read()
    for dp, _, fns in os.walk(os.path.join(tree, 'res/field')) for fn in fns if fn.endswith('.s') and 'route_201' not in dp))
if used:
    raise SystemExit('the starter flags are already used elsewhere: %s' % sorted(set(used)))

t = json.loads(rd('res/text/route_201.json'))
ids = [m['id'] for m in t['messages']]
if 'Route201_Text_UncReceivedStarter' not in ids:
    t['messages'].append({'id': 'Route201_Text_UncReceivedStarter', 'en_US': '{STRVAR_1 3, 0, 0} received the {STRVAR_1 0, 1, 0}!'})
    t['messages'].append({'id': 'Route201_Text_UncPartyFull', 'en_US': ['You can’t carry any more Pokémon\n', 'with you right now.']})
    wr('res/text/route_201.json', json.dumps(t, indent=2, ensure_ascii=False) + '\n')
    log.append('route_201.json: 2 messages appended (ids %d, %d)' % (len(ids), len(ids) + 1))

s = rd('res/field/maps/route_201/scripts.s')
if 'UncStarters_Briefcase' not in s:
    s = once(s, 'Route201_Briefcase:\n    LockAll\n    FadeScreenOut\n    WaitFadeScreen\n    SetFlag FLAG_HIDE_ROUTE_201_BRIEFCASE\n    RemoveObject LOCALID_BRIEFCASE\n',
             'Route201_Briefcase:\n    GetPlayerStarterSpecies VAR_0x8000\n    GoToIfNe VAR_0x8000, 0, UncStarters_Briefcase\n'
             '    LockAll\n    FadeScreenOut\n    WaitFadeScreen\n    RemoveObject LOCALID_BRIEFCASE\n', 'Route201_Briefcase')
    body = ['UncStarters_Briefcase:', '    LockAll']
    for sp, fl in FLAGS.items():
        body.append('    CallIfEq VAR_0x8000, %s, UncStarters_Mark%s' % (sp, sp[8:].title()))
    body += [
        '    GetPartyCount VAR_RESULT',
        '    GoToIfEq VAR_RESULT, 6, UncStarters_PartyFull',
        '    FadeScreenOut',
        '    WaitFadeScreen',
        '    StartChooseStarterScene',
        '    SaveChosenStarter',
        '    ReturnToField',
        '    FadeScreenIn',
        '    WaitFadeScreen',
        '    GetPlayerStarterSpecies VAR_0x8001',
        '    SetVar VAR_PLAYER_STARTER, VAR_0x8000',
    ]
    for sp in FLAGS:
        body.append('    GoToIfEq VAR_0x8001, %s, UncStarters_Try%s' % (sp, sp[8:].title()))
    body += ['    GoTo UncStarters_End', '    End', '']
    for sp, fl in FLAGS.items():
        n = sp[8:].title()
        body += ['UncStarters_Mark%s:' % n, '    SetFlag %s' % fl, '    Return', '']
        body += ['UncStarters_Try%s:' % n, '    GoToIfSet %s, UncStarters_End' % fl, '    SetFlag %s' % fl,
                 '    GoTo UncStarters_Give', '    End', '']
    body += [
        'UncStarters_Give:',
        '    GivePokemon VAR_0x8001, 5, ITEM_NONE, VAR_RESULT',
        '    PlayFanfare SEQ_FANFA4_sseq',
        '    BufferPlayerName 0',
        '    BufferSpeciesNameFromVar 1, VAR_0x8001, 0, 0',
        '    Message Route201_Text_UncReceivedStarter',
        '    WaitFanfare',
        '    WaitButton',
        '    CloseMessage',
    ]
    for fl in FLAGS.values():
        body.append('    GoToIfUnset %s, UncStarters_End' % fl)
    body += [
        '    SetFlag FLAG_HIDE_ROUTE_201_BRIEFCASE',
        '    RemoveObject LOCALID_BRIEFCASE',
        '    GoTo UncStarters_End',
        '    End',
        '',
        'UncStarters_PartyFull:',
        '    Message Route201_Text_UncPartyFull',
        '    WaitButton',
        '    CloseMessage',
        '    GoTo UncStarters_End',
        '    End',
        '',
        'UncStarters_End:',
        '    ReleaseAll',
        '    End',
        '',
    ]
    s = once(s, '\nRoute201_DontBeThatWay:\n', '\n' + '\n'.join(body) + '\nRoute201_DontBeThatWay:\n', 'route_201 insertion point')
    wr('res/field/maps/route_201/scripts.s', s)
    log.append('route_201/scripts.s: briefcase stays after the first pick; A on it offers the other starters')

if 'UncStarters_Reveal' not in s:
    s = once(s, 'Route201_OnTransition:\n', 'Route201_OnTransition:\n    Call UncStarters_Reveal\n', 'Route201_OnTransition')
    rv = ['UncStarters_Reveal:', '    GetPlayerStarterSpecies VAR_MAP_LOCAL_0x00', '    GoToIfEq VAR_MAP_LOCAL_0x00, 0, UncStarters_RevealEnd']
    for fl in FLAGS.values():
        rv.append('    GoToIfUnset %s, UncStarters_RevealShow' % fl)
    rv += ['    Return', '', 'UncStarters_RevealShow:', '    ClearFlag FLAG_HIDE_ROUTE_201_BRIEFCASE', '    Return', '',
           'UncStarters_RevealEnd:', '    Return', '']
    s = once(s, '\nRoute201_DontBeThatWay:\n', '\n' + '\n'.join(rv) + '\nRoute201_DontBeThatWay:\n', 'route_201 insertion point')
    wr('res/field/maps/route_201/scripts.s', s)
    log.append('route_201/scripts.s: OnTransition shows the briefcase again while a starter is left (saves made before this build)')

bad_reveal = 'UncStarters_Reveal:\n    GetPlayerStarterSpecies VAR_0x8004\n    GoToIfEq VAR_0x8004, 0, UncStarters_RevealEnd\n'
if bad_reveal in s:
    s = once(s, bad_reveal, 'UncStarters_Reveal:\n    GetPlayerStarterSpecies VAR_MAP_LOCAL_0x00\n    GoToIfEq VAR_MAP_LOCAL_0x00, 0, UncStarters_RevealEnd\n', 'UncStarters_Reveal repair')
    wr('res/field/maps/route_201/scripts.s', s)
    log.append('route_201/scripts.s: UncStarters_Reveal reads the starter into VAR_MAP_LOCAL_0x00 (0x4000), not VAR_0x8004')


def on_entry_blocks(text, first):
    labels = {}
    name = None
    for line in text.split('\n'):
        m = re.match(r'^(\w+):\s*$', line)
        if m:
            name = m.group(1)
            labels.setdefault(name, [])
            continue
        if name is not None:
            labels[name].append(line)
    seen = []
    todo = [first]
    while todo:
        lab = todo.pop()
        if lab in seen or lab not in labels:
            continue
        seen.append(lab)
        for line in labels[lab]:
            for target in re.findall(r'\b(?:Call|GoTo)\w*\s+(?:[^,\n]*,\s*)*(\w+)\s*$', line):
                if target in labels:
                    todo.append(target)
            if re.match(r'^\s*(End|Return)\s*$', line):
                break
    return [(lab, labels[lab]) for lab in seen]


wild = []
for lab, body in on_entry_blocks(s, 'Route201_OnTransition'):
    for line in body:
        if re.match(r'^\s*(End|Return)\s*$', line):
            break
        if re.search(r'\bVAR_0x8[0-9A-Fa-f]{3}\b', line):
            wild.append('%s: %s' % (lab, line.strip()))
if wild:
    raise SystemExit('route_201 on-entry script uses a script-task variable (0x8000 and up), which an on-entry script has no task for: ' + '; '.join(wild))

if code:
    m = rd('src/underground/mining.c')
    a_old = '{ .itemID = MINING_TREASURE_ARMOR_FOSSIL, .oddTIDWeight = 0, .evenTIDWeight = 25, .oddTIDNatDexWeight = 0, .evenTIDNatDexWeight = 12,'
    a_new = '{ .itemID = MINING_TREASURE_ARMOR_FOSSIL, .oddTIDWeight = 25, .evenTIDWeight = 25, .oddTIDNatDexWeight = 12, .evenTIDNatDexWeight = 12,'
    s_old = '{ .itemID = MINING_TREASURE_SKULL_FOSSIL, .oddTIDWeight = 25, .evenTIDWeight = 0, .oddTIDNatDexWeight = 12, .evenTIDNatDexWeight = 0,'
    s_new = '{ .itemID = MINING_TREASURE_SKULL_FOSSIL, .oddTIDWeight = 25, .evenTIDWeight = 25, .oddTIDNatDexWeight = 12, .evenTIDNatDexWeight = 12,'
    if a_new not in m:
        m = once(m, a_old, a_new, 'armor fossil row')
        m = once(m, s_old, s_new, 'skull fossil row')
        wr('src/underground/mining.c', m)
        log.append('mining.c: Armor and Skull Fossil both dig up for odd and even trainer IDs')

print('\n'.join(log) if log else 'already applied')
