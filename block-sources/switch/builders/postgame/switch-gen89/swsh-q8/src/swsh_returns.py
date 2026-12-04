# UNC Switch Gen 8 source, round 8: block RETURNS (Sword / Shield 1.3.1), owner's answer 5 on the ROM side.
# After the Champion (FSYS_GAME_CLEAR), the legendaries the base build does not yet bring back return:
# Regirock / Regice / Registeel, Regieleki + Regidrago (when both are caught), Regigigas, Spiritomb and the three
# Galarian birds. Same flags the is2l Switch unlock table clears save-side, done here by the game's own zone-init
# scripts, before the zone's retail init runs (so the retail spawn logic sees the cleared flag). Quiet: nothing is
# shown, nothing is given; the Pokemon is simply there again to battle and catch, once per visit.
# Switchable in ../build_q8.sh (BLOCKS+=(RETURNS)); each line of TABLE below can be commented out on its own.
# ---------------------------------------------------------------- editable table
CLEAR = 9010327285021969031                    # FSYS_GAME_CLEAR
GIGAS = 6306433752548543123                    # FE_CAPTURE_REGIGIGASU
TABLE = [
    # script,              call site, flags reset when all of `need` are set (need always includes CLEAR), extra works set to 0
    ('init_z_d0801',       0x148, dict(need=[GIGAS, 5235063721864168678], reset=[5235063721864168678], works=[])),        # Regirock (FE_CAPTURE_REGIROCK)
    ('init_z_d0802',       0x148, dict(need=[GIGAS, 2955062946427034938], reset=[2955062946427034938], works=[])),        # Regice (FE_CAPTURE_REGIICE)
    ('init_z_d0803',       0x148, dict(need=[GIGAS, -1470266661199161234], reset=[-1470266661199161234], works=[])),      # Registeel (FE_CAPTURE_REGISTEEL)
    ('init_z_d0811',       0x148, dict(need=[GIGAS, -6930916138724692942, -6939524215260253836],                            # Regieleki + Regidrago both caught:
                                       reset=[-6930916138724692942, -6939524215260253836],                                 # FE_CAPTURE_REDEN / REDRA,
                                       works=[-590372160777702502, -4039572110048678604])),                                # pattern choice + door state -> choose again
    ('init_z_wr03onload',  0x030, dict(need=[GIGAS], reset=[GIGAS], works=[])),                                             # Regigigas (Crown Tundra)
    ('init_z_wr03onload',  0x030, dict(need=[2476325126371614725], reset=[2476325126371614725], works=[])),                 # Spiritomb (FE_CAPTURE_MIKARUGE)
    ('init_z_wr03onload',  0x030, dict(need=[-3495834723158360666], reset=[-3495834723158360666], works=[])),               # Galarian Articuno (EF_R2_FURIIZAA_GET)
    ('init_z_wr0101',      0xF98, dict(need=[-9011998394686849329], reset=[-9011998394686849329], works=[])),               # Galarian Zapdos (EF_R2_SANDAA_GET)
    ('init_z_wr0201',      0x23B8, dict(need=[-517843318057167958], reset=[-517843318057167958], works=[])),                # Galarian Moltres (EF_R2_FAIYAA_GET)
]
# Regi caves wait for Regigigas to be caught first, so Regigigas' own requirement (the Regis caught) is never pulled
# away from under it; Regigigas returns on every Crown Tundra entry and needs the Regis caught again, as retail.
# ----------------------------------------------------------------
import os, sys, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(W, 'swsh-mod', 'tools'))
from swshamx import Amx
PKG = os.path.join(W, 'package', 'b3-20261202')
TID = {'sword': '0100ABF008968000', 'shield': '01008DB008C2C000'}


def source(game, script):
    """The file the block builds on: the base b3 build's copy when it has one (init_z_d0811), else retail."""
    rel = os.path.join('romfs', 'bin', 'script', 'amx', script + '.amx')
    b3 = os.path.join(PKG, game, 'atmosphere', 'contents', TID[game], rel)
    return b3 if os.path.exists(b3) else os.path.join(W, 'extract', game, rel)


def body(p, need, reset, works):
    s = ''
    for k, f in enumerate([CLEAR] + need):
        s += f' push_c {f}\n sysreq_n FlagGet 8\n jzer @{p}_end\n'
    for f in reset:
        s += f' push_c {f}\n sysreq_n FlagReset 8\n'
    for w in works:
        s += f' push_p_c 0\n push_c {w}\n sysreq_n WorkSet 16\n'
    return s


def patch(game, script, rows):
    amx = Amx(source(game, script))
    call_at = rows[0][0]
    assert all(r[0] == call_at for r in rows)
    amx.expect(call_at - 8, 'OP_PUSH_P_C', None)
    amx.expect(call_at, 'OP_CALL')
    orig = call_at + amx.cell(call_at + 8)
    text = ''
    for i, (_, spec) in enumerate(rows):
        p = f'lr{i}'
        text += f'{p}_fn:\n proc\n' + body(p, **spec) + f'{p}_end:\n zero_pri\n retn\n'
    text += 'lr_hook:\n proc\n'
    for i in range(len(rows)):
        text += f' push_p_c 0\n call @lr{i}_fn\n'
    text += f' push_p_c 0\n call @0x{orig:X}\n zero_pri\n retn\n'
    amx.append(text)
    amx.retarget(call_at, 'lr_hook')
    tmp = os.path.join(os.environ.get('TMPDIR', '/tmp'), f'q8-returns-{game}-{script}.amx')
    amx.write(tmp)
    return open(tmp, 'rb').read(), {'call_at': call_at, 'orig': orig, 'hook': amx.labels['lr_hook'],
                                    'fns': [amx.labels[f'lr{i}_fn'] for i in range(len(rows))]}


def returns_files(game):
    out = {}; notes = {}
    by = {}
    for script, call_at, spec in TABLE:
        by.setdefault(script, []).append((call_at, spec))
    for script, rows in by.items():
        data, info = patch(game, script, rows)
        out[f'romfs/bin/script/amx/{script}.amx'] = data
        notes[script] = info
    return out, notes
