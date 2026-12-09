from hookcommon import install
from routines import WK_FIRST_POKETYPE

SCRIPT = 'rigel1_sub_event_011'
WK_STAGE = 7895935521793695896
MSGFILE = 'script/rigel1_sub_011.dat'
Q_GIVE = 1079901685007699678
GIFTS = [
    (0, 722, 5865223260628605583, -2773977241292557504),
    (1, 725, 7141378133943090929, -2715029341154945249),
    (2, 728, -6110406486580860004, 4005379770528313145),
]


def body(p):
    b = f"""
 push_c {WK_STAGE}
 sysreq_n WorkGet 8
 const_p_alt 9
 jsless @{p}_end
"""
    for k, species, gift, flag in GIFTS:
        if k < 2:
            own = f"""
 push_c {WK_FIRST_POKETYPE}
 sysreq_n WorkGet 8
 eq_p_c_pri {k}
 jnz @{p}_g{k}_skip
"""
        else:
            own = f"""
 push_c {WK_FIRST_POKETYPE}
 sysreq_n WorkGet 8
 eq_p_c_pri 0
 jnz @{p}_g{k}_go
 push_c {WK_FIRST_POKETYPE}
 sysreq_n WorkGet 8
 eq_p_c_pri 1
 jzer @{p}_g{k}_skip
{p}_g{k}_go:
"""
        b += own + f"""
 push_c {flag}
 sysreq_n FlagGet 8
 jnz @{p}_g{k}_skip
 push_c {Q_GIVE}
 push_p_c ${MSGFILE}
 push_p_c 16
 call @{p}_ask
 jzer @{p}_end
 push_c {flag}
 push_p_c {species}
 push_c {gift}
 push_p_c 24
 call @{p}_give
 jump @{p}_end
{p}_g{k}_skip:
"""
    return b


def apply(amx):
    a = install(amx, 'dg', 0x9478, 0x96A8, body('dg'))
    return [f'{SCRIPT}: Diglett man talk case 0x707bf3f15fcd87ae CALL 0x9478 -> 0x{a:X} (original 0x96A8, then one of the two Alola starters the reward did not give, one per talk)']
