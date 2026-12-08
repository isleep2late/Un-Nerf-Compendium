#!/usr/bin/env python3
import argparse, hashlib, json, os, re, shutil, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dpscript as D
import romfs

CHAMPION = 0x964
BATTLE_FLAG = 0x8E
MANAPHY_FLAG = 0x6D
VITAMINS = set(range(45, 54))
SINGLE_TMS = [1, 2, 3, 5, 9, 12, 19, 23, 28, 34, 39, 41, 42, 43, 46, 47, 48, 49, 50, 51, 55, 56, 57, 60, 62, 63, 64, 65, 66, 67,
              69, 72, 76, 77, 78, 79, 80, 82, 84, 85, 86, 87, 88, 91, 92]
GIFT_FLAGS = {
    36: (0x92, 'TM91 Byron'), 43: (0xC9, 'TM48 Canalave SE house'), 50: (0x75, 'TM76 Roark'), 72: (0x74, 'TM86 Gardenia'),
    82: (0xC2, 'TM67 Eterna Condominiums 2F'), 96: (0x7D, 'TM65 Fantina'), 120: (0x9C, 'TM55 Wake'), 131: (0xCC, 'TM63 Veilstone'),
    132: (0x9D, 'TM60 Maylene'), 136: (0x130, 'TM64 Game Corner'), 154: (0xB6, 'TM57 Volkner'), 170: (0x9E, 'TM72 Candice'),
    396: (0xC5, 'TM78 Route 204 north'), 412: (0xC7, 'TM51 Route 210 south'), 417: (0xC6, 'TM77 Route 211 east'),
    429: (0xCA, 'TM92 Grand Lake west room'), 433: (0xCD, 'TM66 Route 215'), 446: (0xCE, 'TM56 Route 222'),
    1001: (0x83, 'TM88 Floaroma middle house'), 1028: (0xCB, 'TM42 Survival Area south house'),
}
LEGEND_CLEARS = {
    'MAP_NEWMOON_ISLAND_INTERIOR': [(0x25E, 'Darkrai')],
    'MAP_FLOWER_PARADISE': [(0x26F, 'Shaymin')],
    'MAP_HALL_OF_ORIGIN': [(0x26C, 'Arceus')],
    'MAP_TURNBACK_CAVE_GIRATINA_ROOM': [(0x26E, 'Giratina')],
    'MAP_SNOWPOINT_TEMPLE_B5F': [(0x261, 'Regigigas')],
    'MAP_VALOR_CAVERN': [(0x1FE, 'Azelf')],
    'MAP_ACUITY_CAVERN': [(0x1FF, 'Uxie')],
    'MAP_VERITY_CAVERN': [(0x1FD, 'Mesprit (roamer start)')],
    'MAP_FULLMOON_ISLAND_INTERIOR': [(0x26D, 'Cresselia (roamer start)')],
    'MAP_OLD_CHATEAU_2F_ROOM_2': [(0xAB0, 'Rotom TV once-per-visit')],
}
COND_FLIPS = [
    (34, 0x160, 0x158, 0x164, 'Canalave sailor: Darkrai caught no longer blocks the Newmoon ferry (Champion still required)'),
    (230, 0x10C, 0x11E, 0x110, 'Spear Pillar: Arceus caught no longer blocks the Azure Flute stairs (Champion and National Dex still required)'),
    (278, 0x37, 0x120, 0x3B, 'Stark Mountain: Heatran caught no longer hides Heatran (Champion still required)'),
    (329, 0x0C, 0x149, 0x10, 'Old Chateau TV: Rotom caught no longer blocks the TV battle (Champion still required)'),
]


def load_maps(root):
    return D.maps(root)


def item_ball_items(files):
    b = files[370]
    offs, _ = D.script_offsets(b)
    out = {}
    for k, o in enumerate(offs):
        if b[o:o + 4] == b'\x28\x00\x08\x80':
            out[7000 + k] = struct.unpack_from('<H', b, o + 4)[0]
    return out


HIDDEN_FLAG_DELTA = 0x1C66
GIFT_GIVE_SCRIPTS = (0x7FC, 0x7E0)
GLOBAL_TRANSITION_HOSTS = {'MAP_GREAT_MARSH_AREA_1': 'MAP_PASTORIA_GREAT_MARSH_ENTRANCE_1F'}
GIFT_MONS = {90:(0xFB, 'Happiny Egg Hearthome'), 112: (0x131, 'Eevee Bebe')}


def hidden_table(root):
    t = open(os.path.join(root, 'arm9/asm/unk_02038C78.s')).read()
    blk = t.split('UNK_020F2DB4: ; 0x020F2DB4', 1)[1]
    bs = []
    for line in blk.splitlines()[1:]:
        m = re.match(r'\s*\.byte (.*)', line)
        if not m:
            break
        bs += [int(x, 16) for x in m.group(1).split(',')]
    if len(bs) != 229 * 8:
        raise SystemExit('hidden item table: %d bytes, expected %d' % (len(bs), 229 * 8))
    out = {}
    for k in range(229):
        item, qty, rng, pad, idx = struct.unpack_from('<HBBHH', bytes(bs), 8 * k)
        out[idx] = item
    return out


def bg_scripts(evtb):
    n = struct.unpack_from('<I', evtb, 0)[0]
    return [struct.unpack_from('<H', evtb, 4 + 20 * k)[0] for k in range(n)]


def gift_item_sites(root, files):
    import scan
    sites = []
    for n, b, offs in scan.allscripts(root=root):
        d = scan.full(b, offs)
        ps = sorted(d)
        checked = set(d[q][2][0] for q in ps if d[q][0] == 0x20)
        for i, p in enumerate(ps):
            c, name, args = d[p]
            if c == 0x28 and args[0] == 0x8004 and 2 <= args[1] < 328:
                space = False
                run = None
                setf = []
                for q in ps[i + 1:i + 16]:
                    cc, nn, aa = d[q]
                    if cc == 0x7D:
                        space = True
                    if cc == 0x14:
                        run = aa[0]
                    if cc == 0x1E:
                        setf.append(aa[0])
                setf = [f for f in setf if f in checked and f < 0x400]
                if run in GIFT_GIVE_SCRIPTS and space and setf:
                    sites.append((n, args[1], setf[0]))
    return sites


def plan(root, files, gifts=True):
    maps = load_maps(root)
    by_name = {m['name']: m for m in maps}
    balls = item_ball_items(files)
    tm_items = {327 + n for n in SINGLE_TMS}
    edits = {}
    table = []

    def add(m, flag, why):
        e = edits.setdefault(m['id'], {'map': m, 'clear': [], 'extra': [], 'why': []})
        if flag not in e['clear']:
            e['clear'].append(flag)
        e['why'].append(why)

    for m in maps:
        if 'UNUSED' in m['name'] or m['evt'] == 0 and m['id'] != 0:
            continue
        for o in D.objects(files_evt(root, m['evt'])):
            it = balls.get(o['script'])
            if it is None or o['flag'] == 0:
                continue
            if it in tm_items:
                name = 'TM%02d' % (it - 327)
            elif it in VITAMINS:
                name = 'item %d' % it
            else:
                continue
            add(m, o['flag'], 'ball %s flag 0x%X' % (name, o['flag']))
            table.append((m['name'], m['id'], '0x%03X' % o['flag'], name, 'ball'))
    hidden = hidden_table(root)
    for m in maps:
        if 'UNUSED' in m['name'] or m['evt'] == 0 and m['id'] != 0:
            continue
        for s in bg_scripts(files_evt(root, m['evt'])):
            if not 8000 <= s < 8000 + 229:
                continue
            it = hidden.get(s - 8000)
            if it in tm_items:
                name = 'TM%02d' % (it - 327)
            elif it in VITAMINS:
                name = 'item %d' % it
            else:
                continue
            flag = s - HIDDEN_FLAG_DELTA
            add(m, flag, 'hidden %s flag 0x%X' % (name, flag))
            table.append((m['name'], m['id'], '0x%03X' % flag, name, 'hidden'))
    if gifts:
        regive = dict((scr, v) for scr, v in GIFT_MONS.items())
        for scr, item, flag in gift_item_sites(root, files):
            regive.setdefault(scr * 100000 + flag, (flag, 'item %d' % item, scr))
        for key, v in sorted(regive.items()):
            scr = v[2] if len(v) == 3 else key
            flag, why = v[0], v[1]
            users = [m for m in maps if m['scr'] == scr and 'UNUSED' not in m['name']]
            if len(users) != 1:
                table.append(('?', -1, '0x%03X' % flag, why, 'gift skipped: file %d used by %d maps' % (scr, len(users))))
                continue
            add(users[0], flag, 'story gift %s flag 0x%X' % (why, flag))
            table.append((users[0]['name'], users[0]['id'], '0x%03X' % flag, why, 'story gift'))
    for scr, (flag, why) in GIFT_FLAGS.items():
        users = [m for m in maps if m['scr'] == scr and 'UNUSED' not in m['name']]
        if len(users) != 1:
            raise SystemExit('gift script file %d is used by %d maps' % (scr, len(users)))
        add(users[0], flag, 'gift %s flag 0x%X' % (why, flag))
        table.append((users[0]['name'], users[0]['id'], '0x%03X' % flag, why.split()[0], 'gift'))
    for name, lst in LEGEND_CLEARS.items():
        for flag, why in lst:
            add(by_name[name], flag, 'legend %s flag 0x%X' % (why, flag))
            table.append((name, by_name[name]['id'], '0x%03X' % flag, why, 'legend'))
    sp = by_name['MAP_MOUNT_CORONET_SPEAR_PILLAR']
    e = edits.setdefault(sp['id'], {'map': sp, 'clear': [], 'extra': [], 'why': []})
    e['extra'].append('spear_pillar')
    e['why'].append('legend Dialga/Palkia: VAR 0x4098 4 -> 5 so the post-game encounter is set up again')
    table.append((sp['name'], sp['id'], 'VAR 0x4098', 'Dialga/Palkia', 'legend'))
    hq = by_name['MAP_VEILSTONE_GALACTIC_HEADQUARTERS_4F_1']
    e = edits.setdefault(hq['id'], {'map': hq, 'clear': [], 'extra': [], 'why': []})
    e['extra'].append('cyrus')
    e['why'].append('gift Master Ball: Cyrus and his trigger come back (VAR 0x40D6 1 -> 0, flag 0x1DC cleared)')
    table.append((hq['name'], hq['id'], 'VAR 0x40D6 / 0x1DC', 'Master Ball (Cyrus)', 'gift'))
    for mid in sorted(edits):
        m = edits[mid]['map']
        ents, _ = D.init_entries(files[m['ini']])
        t2 = [x for x in ents if x[0] == 2]
        if t2 and t2[0][1] >= 1000:
            host = by_name.get(GLOBAL_TRANSITION_HOSTS.get(m['name'], ''))
            if host is not None and not edits[mid]['extra']:
                hents, _ = D.init_entries(files[host['ini']])
                ht2 = [x for x in hents if x[0] == 2]
                users = [u for u in maps if u['scr'] == host['scr'] and 'UNUSED' not in u['name']]
                if not (ht2 and ht2[0][1] >= 1000) and len(users) == 1:
                    for flag, w in zip(edits[mid]['clear'], edits[mid]['why']):
                        add(host, flag, w + ' (hosted for %s)' % m['name'])
                        table.append((host['name'], host['id'], '0x%03X' % flag, w, 'redirect from %s (its OnTransition is global script %d)' % (m['name'], t2[0][1])))
                    del edits[mid]
                    continue
            for w in edits[mid]['why']:
                table.append((m['name'], mid, '-', w, 'skipped: OnTransition is global script %d' % t2[0][1]))
            del edits[mid]
    return maps, edits, table


_evt_cache = {}


def files_evt(root, n):
    if n not in _evt_cache:
        _evt_cache[n] = open(D.evt_path(n, root), 'rb').read()
    return _evt_cache[n]


def transition_code(e, orig_off):
    a = D.Asm()
    a.if_unset_goto(CHAMPION, 'out')
    a.if_set_goto(BATTLE_FLAG, 'out')
    for f in e['clear']:
        a.clearflag(f)
    if 'spear_pillar' in e['extra']:
        a.cmpvar(0x4098, 4).goto_if(5, 'sp_done').setvar(0x4098, 5).label('sp_done')
    if 'cyrus' in e['extra']:
        a.cmpvar(0x40D6, 1).goto_if(5, 'cy_done').clearflag(0x1DC).setvar(0x40D6, 0).label('cy_done')
    a.label('out')
    if orig_off is None:
        a.end()
    else:
        a.goto(('abs', orig_off))
    return a


def link(a, base):
    out = bytearray(a.b)
    for at, t in a.fix:
        if isinstance(t, tuple):
            dst = t[1]
        else:
            dst = base + a.labels[t]
        struct.pack_into('<i', out, at, dst - (base + at + 4))
    return bytes(out)


def append(b, a):
    b = bytearray(b)
    while len(b) % 2:
        b.append(0)
    base = len(b)
    b += link(a, base)
    return b, base


DELIVERY = {'egg': True}


def deliveryman(b):
    b = bytearray(b)
    offs, _ = D.script_offsets(b)
    if len(offs) != 2:
        raise SystemExit('mart script file has %d scripts, expected 2' % len(offs))
    gi1 = 0x1A
    tk = 0x47
    assert b[gi1:gi1 + 3] == b'\x1c\x00\x01' and gi1 + 7 + struct.unpack_from('<i', b, gi1 + 3)[0] == 0x2B, 'mart OnTransition branch not where expected'
    assert b[tk:tk + 6] == struct.pack('<HHH', 0x11, 0x800C, 0) and b[tk + 6:tk + 9] == b'\x1c\x00\x01' \
        and tk + 13 + struct.unpack_from('<i', b, tk + 9)[0] == 0xEE, 'deliveryman gift check not where expected'
    L_SHOW, L_HIDE, L_NOGIFT, L_CLOSE, L_GIFT = 0x21, 0x2B, 0xEE, 0xF9, 0x54
    egg = DELIVERY['egg']

    n1 = D.Asm()
    n1.if_unset_goto(CHAMPION, ('abs', L_HIDE))
    for item in (0x1C6, 0x1C4, 0x1C7):
        n1.h(0x7E, item, 1, 0x800C).cmpvar(0x800C, 0).goto_if(1, ('abs', L_SHOW))
    if egg:
        n1.if_unset_goto(MANAPHY_FLAG, ('abs', L_SHOW))
    n1.goto(('abs', L_HIDE))
    b, base1 = append(b, n1)
    struct.pack_into('<i', b, gi1 + 3, base1 - (gi1 + 7))

    n2 = D.Asm()
    n2.h(0x29, 0x8007, 0x800C)
    n2.if_unset_goto(CHAMPION, 'events')
    for item, lab in ((0x1C6, 'g_member'), (0x1C4, 'g_oak'), (0x1C7, 'g_flute')):
        n2.h(0x7E, item, 1, 0x800C).cmpvar(0x800C, 0).goto_if(1, lab)
    if egg:
        n2.if_unset_goto(MANAPHY_FLAG, 'g_egg')
    n2.label('events')
    n2.cmpvar(0x8007, 0).goto_if(1, ('abs', L_NOGIFT))
    n2.goto(('abs', L_GIFT))
    n2.label('greet')
    n2.h(0x1B6, 0x800C)
    n2.cmpvar(0x800C, 0).goto_if(1, 'gr0')
    n2.cmpvar(0x800C, 1).goto_if(1, 'gr1')
    n2.h(0xCD).by(0).h(0x2C).by(2).ret()
    n2.label('gr0').h(0xCD).by(0).h(0x2C).by(0).ret()
    n2.label('gr1').h(0xCD).by(0).h(0x2C).by(1).ret()
    for item, lab, var, magic, msg in ((0x1C6, 'g_member', 0x4043, 0x1209, 14), (0x1C4, 'g_oak', 0x4044, 0x1112, 15),
                                       (0x1C7, 'g_flute', 0x4045, 0x1123, 16)):
        n2.label(lab)
        n2.call('greet')
        n2.setvar(0x8004, item).setvar(0x8005, 1)
        n2.h(0x7D, 0x8004, 0x8005, 0x800C).cmpvar(0x800C, 0).goto_if(1, 'full')
        n2.h(0x4E, 0x486)
        n2.h(0x7B, 0x8004, 0x8005, 0x800C)
        n2.setvar(var, magic)
        n2.h(0xCD).by(0).h(0x2C).by(msg)
        n2.h(0x4F)
        n2.h(0x2C).by(0x11).h(0x31)
        n2.goto(('abs', L_CLOSE))
    if egg:
        n2.label('g_egg')
        n2.call('greet')
        n2.h(0x177, 0x800C).cmpvar(0x800C, 6).goto_if(1, 'pfull')
        n2.h(0x4E, 0x486)
        n2.h(0x97, 490, 8)
        n2.setflag(MANAPHY_FLAG)
        n2.h(0xCD).by(0).h(0x2C).by(13)
        n2.h(0x4F)
        n2.h(0x2C).by(0x11).h(0x31)
        n2.goto(('abs', L_CLOSE))
        n2.label('pfull')
        n2.h(0x2C).by(4).h(0x31)
        n2.goto(('abs', L_CLOSE))
    n2.label('full')
    n2.h(0x14, 0x7E1)
    n2.goto(('abs', L_CLOSE))
    b, base2 = append(b, n2)
    b[tk:tk + 2] = struct.pack('<H', 0x16)
    struct.pack_into('<i', b, tk + 2, base2 - (tk + 6))
    b[tk + 6:tk + 13] = struct.pack('<HHH', 0x16, 0, 0)[:7].ljust(7, b'\x00')
    return bytes(b)


CYRUS_FILE = 336
CYRUS_PAT = (struct.pack('<HHH', 0x28, 0x8004, 1) + struct.pack('<HHH', 0x28, 0x8005, 1)
             + struct.pack('<HHHH', 0x7D, 0x8004, 0x8005, 0x800C) + struct.pack('<HHH', 0x11, 0x800C, 1) + b'\x1d\x00\x01')


def cyrus_bagfull(b):
    b = bytearray(b)
    if b.count(CYRUS_PAT) != 1:
        raise SystemExit('Cyrus Master Ball give not found once in file %d' % CYRUS_FILE)
    at_call = b.find(CYRUS_PAT) + len(CYRUS_PAT) - 3
    tgt = at_call + 7 + struct.unpack_from('<i', b, at_call + 3)[0]
    if b[tgt:tgt + 6] != struct.pack('<HH', 0x14, 0x7FC) + struct.pack('<H', 0x1B):
        raise SystemExit('Cyrus give subroutine is not RunScriptWait 0x7FC; Return')
    a = D.Asm()
    a.cmpvar(0x800C, 0).goto_if(1, 'full').h(0x14, 0x7FC).ret().label('full').h(0x14, 0x7E1).ret()
    b2, base = append(b, a)
    b2[at_call + 2] = 3
    struct.pack_into('<i', b2, at_call + 3, base - (at_call + 7))
    return bytes(b2)


def build_files(root, maps, edits, files):
    files = list(files)
    files[CYRUS_FILE] = cyrus_bagfull(files[CYRUS_FILE])
    ini_users = {}
    for m in maps:
        ini_users.setdefault(m['ini'], []).append(m['id'])
    header_changes = {}
    log = []
    for scr, at_chk, flag, at_goto, why in COND_FLIPS:
        b = bytearray(files[scr])
        if b[at_chk:at_chk + 4] != struct.pack('<HH', 0x20, flag) or b[at_goto:at_goto + 3] != b'\x1c\x00\x01':
            raise SystemExit('cond flip pre-image mismatch in file %d at %X' % (scr, at_chk))
        b[at_goto + 2] = 2
        files[scr] = bytes(b)
        log.append('file %d @%X: CheckFlag 0x%X branch made never-taken: %s' % (scr, at_goto, flag, why))
    for mid in sorted(edits):
        e = edits[mid]
        m = e['map']
        sb = bytearray(files[m['scr']])
        ini_no = m['ini']
        ini = bytearray(files[ini_no])
        ents, endp = D.init_entries(ini)
        t2 = [x for x in ents if x[0] == 2]
        orig_off = None
        if t2:
            sid = t2[0][1]
            if sid >= 1000:
                raise SystemExit('%s: OnTransition is global script %d' % (m['name'], sid))
            offs, _ = D.script_offsets(sb)
            orig_off = offs[sid - 1]
        offs, _ = D.script_offsets(sb)
        a = transition_code(e, None if orig_off is None else orig_off + 4)
        sb2, _ = D.add_script_entry(sb, 0)
        sb2, base = append(sb2, a)
        n = len(offs)
        struct.pack_into('<i', sb2, n * 4, base - (n * 4 + 4))
        new_id = n + 1
        chk, _ = D.script_offsets(sb2)
        if len(chk) != n + 1 or chk[-1] != base or (orig_off is not None and chk[t2[0][1] - 1] != orig_off + 4):
            raise SystemExit('%s: script table rewrite check failed' % m['name'])
        files[m['scr']] = bytes(sb2)
        if t2:
            p = t2[0][2]
            struct.pack_into('<H', ini, p + 1, new_id)
        else:
            ini = bytearray(struct.pack('<BHH', 2, new_id, 0)) + ini
        if len([u for u in ini_users[ini_no] if u != mid]) > 0:
            new_no = len(files)
            files.append(bytes(ini))
            header_changes[mid] = new_no
            log.append('%s: level script file %d is shared, cloned to %d' % (m['name'], ini_no, new_no))
        else:
            files[ini_no] = bytes(ini)
        log.append('%s (id %d): script %d appended as local %d; clears %s%s' % (
            m['name'], mid, m['scr'], new_id, ' '.join('0x%X' % f for f in e['clear']),
            (' + ' + ','.join(e['extra'])) if e['extra'] else ''))
    log.append('file %d: Cyrus Master Ball give now runs the bag-full script 0x7E1 when the bag is full' % CYRUS_FILE)
    files[373] = deliveryman(files[373])
    log.append('file 373 (Poke Mart scripts 10200/10201): after the Champion the deliveryman first gives the Member Card, Oak\'s Letter, Azure Flute%s, then any queued or PC event gift' % (', the Manaphy Egg' if DELIVERY['egg'] else ''))
    return files, header_changes, log


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pret', default=os.path.expanduser('~/AI/pret/pokediamond'))
    ap.add_argument('--rom', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--report', required=True)
    ap.add_argument('--no-gifts', action='store_true')
    ap.add_argument('--no-egg', action='store_true')
    a = ap.parse_args()
    root = a.pret
    nfiles = len([f for f in os.listdir(os.path.join(root, 'files/fielddata/script/scr_seq_release')) if f.endswith('.bin')])
    pret_files = [open(D.scr_path(i, root), 'rb').read() for i in range(nfiles)]
    maps, edits, table = plan(root, pret_files, gifts=not a.no_gifts)

    rom = bytearray(open(a.rom, 'rb').read())
    code = bytes(rom[0x0C:0x10]).decode()
    if code not in ('ADAE', 'APAE'):
        raise SystemExit('not Diamond/Pearl USA')
    fid = romfs.fnt_lookup(rom, 'fielddata/script/scr_seq_release.narc')
    s, e = romfs.fat_entry(rom, fid)
    old = bytes(rom[s:e])
    files, btnf, head = romfs.narc_unpack(old)
    if len(files) != nfiles:
        raise SystemExit('the ROM script archive has %d files, the decompilation %d' % (len(files), nfiles))
    layered = [i for i in range(nfiles) if files[i] != pret_files[i]]
    DELIVERY['egg'] = not a.no_egg
    newfiles, header_changes, log = build_files(root, maps, edits, files)
    touched = [i for i in range(nfiles) if newfiles[i] != files[i]]
    log.append('script files already changed in the input ROM: %s; of those edited here: %s' % (layered, sorted(set(layered) & set(touched))))
    narc = romfs.narc_pack(newfiles, btnf, head)
    a9o = romfs.u32(rom, 0x20)
    hdr = 0x0EEDBC
    for m in maps:
        o = a9o + hdr + 24 * m['id']
        if struct.unpack_from('<HH', rom, o + 4) != (m['scr'], m['ini']) or struct.unpack_from('<H', rom, o + 16)[0] != m['evt']:
            raise SystemExit('map header table not at the expected ARM9 offset for map %d' % m['id'])
    for mid, new_ini in header_changes.items():
        struct.pack_into('<H', rom, a9o + hdr + 24 * mid + 6, new_ini)
    rom, where = romfs.replace_file(bytes(rom), fid, narc)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    open(a.out, 'wb').write(rom)
    changed = [i for i, f in enumerate(newfiles) if i >= len(files) or files[i] != f]
    rep = {
        'game': code, 'input_sha1': hashlib.sha1(open(a.rom, 'rb').read()).hexdigest(),
        'output': os.path.abspath(a.out), 'output_sha1': hashlib.sha1(rom).hexdigest(),
        'narc_files': len(newfiles), 'narc_offset': hex(where), 'narc_size': len(narc),
        'changed_script_files': changed, 'header_changes': {maps[k]['name']: v for k, v in header_changes.items()},
        'log': log, 'table': table,
    }
    json.dump(rep, open(a.report, 'w'), indent=1)
    print('%s -> %s sha1 %s (%d script files changed, %d new)' % (code, a.out, rep['output_sha1'], len(changed), len(newfiles) - len(files)))


if __name__ == '__main__':
    main()
