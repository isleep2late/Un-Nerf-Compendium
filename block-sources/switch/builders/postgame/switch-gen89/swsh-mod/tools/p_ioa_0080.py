from hookcommon import install
from routines import offer

SCRIPT = 'rigel01_main_event_0080'
F_BULBA = 617028240160327497
F_SQUIRTLE = 1766601674848741880
G_BULBA = -1577699776785897368
G_SQUIRTLE = 7194431701782786331
Q_BULBA = 5310585974342620750
Q_SQUIRTLE = 5310584874830992539
MSGFILE = 'script/rigel1_main_0080.dat'


def body(p):
    b = f"""
 push_c {F_SQUIRTLE}
 sysreq_n FlagGet 8
 jzer @{p}_b_skip
"""
    b += offer(p, 'b', G_BULBA, 1, F_BULBA, MSGFILE, Q_BULBA)
    b += f"""
 push_c {F_BULBA}
 sysreq_n FlagGet 8
 jzer @{p}_q_skip
"""
    b += offer(p, 'q', G_SQUIRTLE, 7, F_SQUIRTLE, MSGFILE, Q_SQUIRTLE)
    return b


def apply(amx):
    a = install(amx, 'ia', 0xB248, 0x10608, body('ia'))
    return [f'{SCRIPT}: Honey post-event talk case 0xafbfd1974311deed CALL 0xB248 -> 0x{a:X} (original 0x10608, then the other of Bulbasaur/Squirtle)']
