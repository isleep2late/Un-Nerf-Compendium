from routines import library
from recur import battle_library

SCRIPT = 'z_d0102'
W_SCENE = 6910712898869243
Q_READY = -3287389420007241895
MSGFILE = 'script/main_event_3180.dat'
E_ZACIAN = -2181130399875538470
E_ZAMAZENTA = -2181162285712756589
HOSTS = [(0x3E88, 0x3FA8, 0x864732ce23618ccd), (0x3E60, 0x3F90, 0xcd17f74b94988502)]


def hero(p, tag, species, enc, effect, item):
    return f"""
 push_p_c 0
 push_p_c {species}
 push_p_c 1
 push_p_c 3
 sysreq_n PG_WordSetRegister 32
 push_p_c 1
 push_p_c {item}
 push_p_c 2
 push_p_c 11
 sysreq_n PG_WordSetRegister 32
 push_c {Q_READY}
 push_p_c ${MSGFILE}
 push_p_c 16
 call @{p}_ask
 jzer @{p}_end
 push_p_c {species}
 push_p_c {effect}
 push_c {enc}
 push_p_c 24
 call @{p}_battle
 jump @{p}_end
"""


def apply(amx):
    p = 'zw'
    notes = []
    for call_at, orig, _ in HOSTS:
        amx.expect(call_at - 8, 'OP_PUSH_P_C', None)
        amx.expect(call_at, 'OP_CALL')
        if call_at + amx.cell(call_at + 8) != orig:
            raise ValueError('call at 0x%X does not target 0x%X' % (call_at, orig))
    body = library(p) + battle_library(p)
    for k, (call_at, orig, _) in enumerate(HOSTS):
        body += f"""
{p}_hook{k}:
 proc
 push_p_c 0
 call @0x{orig:X}
 push_p_c 0
 call @{p}_offer
 zero_pri
 retn
"""
    body += f"""
{p}_offer:
 proc
 push_c {W_SCENE}
 sysreq_n WorkGet 8
 const_p_alt 3190
 jsless @{p}_end
 sysreq_n RomGetVersion 0
 eq_p_c_pri 44
 jzer @{p}_shield
"""
    body += hero(p, 'sw', 888, E_ZACIAN, 41, 1103)
    body += f"""
{p}_shield:
"""
    body += hero(p, 'sh', 889, E_ZAMAZENTA, 42, 1104)
    body += f"""
{p}_end:
 zero_pri
 retn
"""
    amx.append(body)
    for k, (call_at, orig, obj) in enumerate(HOSTS):
        amx.retarget(call_at, f'{p}_hook{k}')
        notes.append(f'{SCRIPT}: talk case 0x{obj:x} CALL 0x{call_at:X} -> 0x{amx.labels[f"{p}_hook{k}"]:X} (original 0x{orig:X}, then the hero re-battle once WK_SCENE_MAIN_MASTER >= 3190)')
    return notes
