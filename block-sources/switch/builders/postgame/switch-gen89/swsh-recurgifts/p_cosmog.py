from recurgift import install

SCRIPT = 'rigel2_sub_event_017'
CALL = 0x7198
ORIG = 0x7B18
FE_GIVEN = -1985018850710194305
GIFT = -5441088204977240414
SPECIES = 789
Q = -3300436302441903979
MSGFILE = 'script/rigel2_sub_017.dat'
STATE = f""" push_c {FE_GIVEN}
 sysreq_n FlagGet 8"""


def apply(amx):
    a = install(amx, 'cg', CALL, ORIG, STATE, Q, MSGFILE, GIFT, SPECIES)
    return [f'{SCRIPT}: Freezington old lady talk case 0x5b85707e0112b234 CALL 0x{CALL:X} -> 0x{a:X}: the original handler 0x{ORIG:X}, then, when Cosmog was already given before this talk, the offer of another one (every talk)']
