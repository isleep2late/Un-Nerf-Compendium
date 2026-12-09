from routines import library, MSG_BOXFULL, MSG_POKEGET

SCRIPT = 'pokemoncenter'
CASE_CALL = 0xB750
ORIG = 0xEC58
EV_ID = 0x7E57
MSGFILE = 'common/mystery.dat'
Q_GET = 7645583575049723577
T_BOX = 8689789369682182593
T_PARTY = 8689786071147297960


def body(p):
    lib = library(p)
    lib = lib[:lib.index(f'{p}_full:')]
    return lib + f"""
{p}_hook:
 proc
 push_p_c 0
 call @{p}_offer
 push_p_c 0
 call @0x{ORIG:X}
 zero_pri
 retn
{p}_q:
 proc
 push_p_s 24
 push_p_c {EV_ID}
 push_p_c 0
 sysreq_n PokePartyGetParam 24
 retn
{p}_recv:
 proc
 push_p_c $script/common_scr.dat
 push_p_c 8
 call @{p}_msgload
 push_p_c $Play_me_or_st_poke_get
 sysreq_n SoundPostEvent 8
 push_p_c 0
 push_p_c 0
 push_p_c 0
 push_p_c 1
 sysreq_n PG_WordSetRegister 32
 push_p_c 0
 push_p_s 24
 push_p_c 1
 push_p_c 3
 sysreq_n PG_WordSetRegister 32
 push_c {MSG_POKEGET}
 push_p_c 8
 call @{p}_say
 push_p_c 0
 call @{p}_finish
 sysreq_n MsgWinClose 0
 sysreq_n ExtraMsgUnload 0
 zero_pri
 retn
{p}_offer:
 proc
 stack_p -8
{p}_loop:
 push_p_c 0
 push_p_c 8
 call @{p}_q
 jzer @{p}_done
 push_c {Q_GET}
 push_p_c ${MSGFILE}
 push_p_c 16
 call @{p}_ask
 jzer @{p}_done
 push_p_c 1
 push_p_c 8
 call @{p}_q
 stor_p_s_pri -8
 jzer @{p}_done
 load_p_s_pri -8
 eq_p_c_pri 3
 jnz @{p}_noroom
 push_p_c 2
 push_p_c 8
 call @{p}_q
 push_pri
 push_p_c 8
 call @{p}_recv
 load_p_s_pri -8
 eq_p_c_pri 2
 jnz @{p}_tobox
 push_c {T_PARTY}
 push_p_c ${MSGFILE}
 push_p_c 16
 call @{p}_tell
 jump @{p}_loop
{p}_tobox:
 push_c {T_BOX}
 push_p_c ${MSGFILE}
 push_p_c 16
 call @{p}_tell
 jump @{p}_loop
{p}_noroom:
 push_c {MSG_BOXFULL}
 push_p_c $script/field_event.dat
 push_p_c 16
 call @{p}_tell
{p}_done:
 stack_p 8
 zero_pri
 retn
"""


def apply(amx):
    amx.expect(CASE_CALL - 8, 'OP_PUSH_P_C', None)
    amx.expect(CASE_CALL, 'OP_CALL')
    assert CASE_CALL + amx.cell(CASE_CALL + 8) == ORIG
    n = len(amx.natives)
    amx.append(body('pe'))
    assert len(amx.natives) == n
    amx.retarget(CASE_CALL, 'pe_hook')
    return [f'{SCRIPT}: Rotomi talk case 0xba7578b2d64cc142 CALL 0x{CASE_CALL:X} -> pe_hook (0x{amx.labels["pe_hook"]:X}): the delivery offer, then the original handler 0x{ORIG:X}']
