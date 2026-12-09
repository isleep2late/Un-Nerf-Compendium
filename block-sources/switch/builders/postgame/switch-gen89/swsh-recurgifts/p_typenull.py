from recurgift import install

SCRIPT = 'sub_event_040'
CALL = 0x95C8
ORIG = 0x96D0
WK_GIVEN = -6428975327720169943
GIFT = -777827344859655328
SPECIES = 772
Q = -2424658011278368742
MSGFILE = 'script/sub_event_040.dat'
STATE = f""" push_c {WK_GIVEN}
 sysreq_n WorkGet 8
 eq_p_c_pri 1"""


def apply(amx):
    a = install(amx, 'tn', CALL, ORIG, STATE, Q, MSGFILE, GIFT, SPECIES)
    return [f'{SCRIPT}: Battle Tower League staff talk case 0xbee737b8900fb09b CALL 0x{CALL:X} -> 0x{a:X}: the original handler 0x{ORIG:X}, then, when Type: Null was already given before this talk, the offer of another one (every talk)']
