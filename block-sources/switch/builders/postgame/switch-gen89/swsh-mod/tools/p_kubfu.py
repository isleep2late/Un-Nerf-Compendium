from hookcommon import install
from routines import offer

SCRIPT = 'rigel1_sub_event_023'
F_EVOLVED = 2100809695369642604
F_KUBFU2 = -8176526546831073465
G_KUBFU = 549614394000652575
Q_KUBFU = -108665441889838439
MSGFILE = 'script/rigel1_main_0180.dat'


def apply(amx):
    p = 'kb'
    b = f"""
 push_c {F_EVOLVED}
 sysreq_n FlagGet 8
 jzer @{p}_k_skip
"""
    b += offer(p, 'k', G_KUBFU, 891, F_KUBFU2, MSGFILE, Q_KUBFU)
    a = install(amx, p, 0x3D60, 0x3E30, b)
    return [f'{SCRIPT}: Mustard rematch talk case 0x707f79f15fd0a137 CALL 0x3D60 -> 0x{a:X} (original 0x3E30, then a second Kubfu once the first has evolved)']
