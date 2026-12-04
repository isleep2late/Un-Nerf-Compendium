from hookcommon import install
from routines import offer

SCRIPT = 'z_d0701'
F_CROWN = 2399804499619797872
F_HAKUBA = -4281394442619452739
F_STEED2 = -1235655908805952530
G_GLASTRIER = -9182814289573385288
G_SPECTRIER = -2713430879849103143
Q_GLASTRIER = -321711778620728474
Q_SPECTRIER = -321712878132356685
MSGFILE = 'script/rigel2_main_0145.dat'


def apply(amx):
    p = 'sd'
    b = f"""
 push_c {F_CROWN}
 sysreq_n FlagGet 8
 jzer @{p}_end
 push_c {F_HAKUBA}
 sysreq_n FlagGet 8
 jzer @{p}_g_pre
"""
    b += offer(p, 's', G_SPECTRIER, 897, F_STEED2, MSGFILE, Q_SPECTRIER)
    b += f"""
 jump @{p}_end
{p}_g_pre:
"""
    b += offer(p, 'g', G_GLASTRIER, 896, F_STEED2, MSGFILE, Q_GLASTRIER)
    a = install(amx, p, 0xB98, 0xEA8, b)
    return [f'{SCRIPT}: Crown Shrine basket case 0xa3386dd7ad18c8af CALL 0xB98 -> 0x{a:X} (original 0xEA8, then the other steed after the Crown event)']
