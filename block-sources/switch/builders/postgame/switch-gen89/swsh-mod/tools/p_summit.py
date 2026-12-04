import json
import os

from hookcommon import install
from routines import library
from recur import battle_library
import p_weald as W

SCRIPT = 'z_d0602'
F_CLEAR = 9010327285021969031
HOST = 0xC401584B8F53774B
SPEC = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'spec', 'eternatus_encounter.json')
E_ETERNATUS = json.load(open(SPEC))['new_id_signed']


def apply(amx):
    p = 'ts'
    b = f"""
 push_c {F_CLEAR}
 sysreq_n FlagGet 8
 jzer @{p}_end
"""
    b += W.hero(p, 'et', 890, E_ETERNATUS, -1, 4)
    amx.append(library(p) + battle_library(p))
    a = install(amx, p, 0x30, 0x128, b, needs_library=False)
    return [f'{SCRIPT}: talk case 0x{HOST:x} CALL 0x30 -> 0x{a:X} (original 0x128, then the Eternatus re-battle once FSYS_GAME_CLEAR is set)']
