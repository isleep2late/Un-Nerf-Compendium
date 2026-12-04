from routines import library, offer, hook_stub, WK_FIRST_POKETYPE

SCRIPT = 'z_t0101_i0101'
CASE_CALL = 0x6E98
ORIG = 0x7230
FLAGS = {
    0: 7366852412542367595,
    1: -4419815381316227427,
    2: -4198580626364888800,
}
GIFTS = {
    0: (-3389361034168352474, 810, -5531073936257069792),
    1: (-1868534108329574560, 813, -5531067339187300526),
    2: (2926511046552020493, 816, -5531066239675672315),
}


def apply(amx):
    amx.expect(CASE_CALL - 8, 'OP_PUSH_P_C')
    amx.expect(CASE_CALL, 'OP_CALL')
    assert CASE_CALL + amx.cell(CASE_CALL + 8) == ORIG
    p = 'st'
    body = library(p)
    body += hook_stub(p, 'mama', ORIG)
    body += f"""
{p}_mama_offer:
 proc
 push_p_c 0
 push_p_c 0
 sysreq_n PokePartyGetCount 16
 jzer @{p}_end
"""
    for k in (0, 1, 2):
        gift, species, q = GIFTS[k]
        guard = f"""
 push_c {WK_FIRST_POKETYPE}
 sysreq_n WorkGet 8
 eq_p_c_pri {k}
 jnz @{p}_s{k}_skip
"""
        body += offer(p, f's{k}', gift, species, FLAGS[k], 'script/main_event_0080.dat', q, guard)
    body += f"""
{p}_end:
 zero_pri
 retn
"""
    amx.append(body)
    amx.retarget(CASE_CALL, f'{p}_mama')
    return [f'{SCRIPT}: talk case 0xf05d82956486fa49 (Mum) CALL 0x{CASE_CALL:X} -> {p}_mama (0x{amx.labels[p + "_mama"]:X}), which runs the original handler 0x{ORIG:X} and then the quiet starter offer']
