from hookcommon import install
from routines import offer, library
from recur import battle_library, fused_party
import p_steed as S

SCRIPT = 'z_d0701'
F_CLEAR = 9010327285021969031
Q_CALYREX = 8219359679582192883
MSGFILE = 'script/rigel2_main_0200.dat'
E_ICE = -715046495643569666
E_SHADOW = -2665893367947884410


def rider(p, tag, enc, gift):
    return f"""
 push_p_c 898
 push_p_c 66
 push_c {enc}
 push_p_c 24
 call @{p}_battle
 eq_p_c_pri 5
 jzer @{p}_end
 push_c {gift}
 sysreq_n SetCombinedPokemonSlot 8
 jump @{p}_end
"""


def apply(amx):
    p = 'sd'
    b = f"""
 push_c {S.F_CROWN}
 sysreq_n FlagGet 8
 jzer @{p}_end
 push_c {S.F_HAKUBA}
 sysreq_n FlagGet 8
 jzer @{p}_g_pre
"""
    b += offer(p, 's', S.G_SPECTRIER, 897, S.F_STEED2, S.MSGFILE, S.Q_SPECTRIER)
    b += f"""
 jump @{p}_cal
{p}_g_pre:
"""
    b += offer(p, 'g', S.G_GLASTRIER, 896, S.F_STEED2, S.MSGFILE, S.Q_GLASTRIER)
    b += f"""
{p}_cal:
 push_c {F_CLEAR}
 sysreq_n FlagGet 8
 jzer @{p}_end
 push_p_c 1
 push_p_c 898
 sysreq_n PokeBoxMonsNoExists 16
 jnz @{p}_end
 push_p_c 2
 push_p_c 898
 sysreq_n PokeBoxMonsNoExists 16
 jnz @{p}_end
 push_p_c 0
 call @{p}_fused
 jnz @{p}_end
 push_c {Q_CALYREX}
 push_p_c ${MSGFILE}
 push_p_c 16
 call @{p}_ask
 jzer @{p}_end
 push_c {S.F_HAKUBA}
 sysreq_n FlagGet 8
 jzer @{p}_shadow
"""
    b += rider(p, 'i', E_ICE, S.G_GLASTRIER)
    b += f"""
{p}_shadow:
"""
    b += rider(p, 'h', E_SHADOW, S.G_SPECTRIER)
    amx.append(library(p) + battle_library(p) + fused_party(p, 898))
    a = install(amx, p, 0xB98, 0xEA8, b, needs_library=False)
    return [f'{SCRIPT}: Crown Shrine basket case 0xa3386dd7ad18c8af CALL 0xB98 -> 0x{a:X} (original 0xEA8, then the other steed, then the Calyrex re-battle after the Crown event and the Champion)']
