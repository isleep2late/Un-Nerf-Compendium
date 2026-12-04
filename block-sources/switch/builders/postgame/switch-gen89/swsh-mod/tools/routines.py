WK_FIRST_POKETYPE = -4562270413023387603
MSG_BOXFULL = -7763515063518001126
MSG_POKEGET = -1785521252434788896


def library(p):
    return f"""
{p}_suspend:
 proc
 push_p_s 24
 sysreq_n _Suspend 8
 zero_pri
 zero_alt
 halt 12
 zero_pri
 retn
{p}_msgwait:
 proc
{p}_msgwait_l:
 sysreq_n IsMsgWinEnd_ 0
 jnz @{p}_msgwait_d
 push_p_c 1
 push_p_c 8
 call @{p}_suspend
 jump @{p}_msgwait_l
{p}_msgwait_d:
 zero_pri
 retn
{p}_msgload:
 proc
 push_p_s 24
 sysreq_n ExtraMsgLoad 8
{p}_msgload_l:
 sysreq_n ExtraMsgIsLoaded_ 0
 jnz @{p}_msgload_d
 push_p_c 1
 push_p_c 8
 call @{p}_suspend
 jump @{p}_msgload_l
{p}_msgload_d:
 zero_pri
 retn
{p}_say:
 proc
 push_p_c 0
 push_p_c 0
 push_p_c 0
 push_p_c 0
 push_p_c 0
 push_p_c 1
 push_p_c 60
 push_p_s 24
 push_p_c 0
 push_p_c 0
 sysreq_n MsgWin_ 80
 push_p_c 0
 call @{p}_msgwait
 zero_pri
 retn
{p}_finish:
 proc
 push_p_c 0
 call @{p}_msgwait
 push_p_c 1
 sysreq_n ShowMsgWinCursor_ 8
 sysreq_n ABKeyWait_ 0
 push_p_c 0
 sysreq_n ShowMsgWinCursor_ 8
 push_p_c $Play_UI_common_decide
 sysreq_n SoundPostEvent 8
 zero_pri
 retn
{p}_yesno:
 proc
 push_p_c 0
 push_p_c 0
 push_p_c 1
 push_p_c 0
 push_p_c 0
 push_p_c 0
 push_p_c 0
 sysreq_n YesNoWin_ 56
 push_p_c 12
 sysreq_n TempWorkGet 8
 eq_p_c_pri 0
 retn
{p}_ask:
 proc
 stack_p -8
 push_p_s 24
 push_p_c 8
 call @{p}_msgload
 push_p_c 0
 push_p_c 0
 push_p_c 0
 push_p_c 1
 sysreq_n PG_WordSetRegister 32
 push_p_s 32
 push_p_c 8
 call @{p}_say
 push_p_c 0
 call @{p}_yesno
 stor_p_s_pri -8
 sysreq_n MsgWinClose 0
 sysreq_n ExtraMsgUnload 0
 load_p_s_pri -8
 stack_p 8
 retn
{p}_tell:
 proc
 push_p_s 24
 push_p_c 8
 call @{p}_msgload
 push_p_s 32
 push_p_c 8
 call @{p}_say
 push_p_c 0
 call @{p}_finish
 sysreq_n MsgWinClose 0
 sysreq_n ExtraMsgUnload 0
 zero_pri
 retn
{p}_full:
 proc
 push_p_c 0
 push_p_c 0
 sysreq_n PokePartyGetCount 16
 eq_p_c_pri 6
 jzer @{p}_full_no
 sysreq_n PokeBoxIsFull 0
 jzer @{p}_full_no
 const_p_pri 1
 retn
{p}_full_no:
 zero_pri
 retn
{p}_give:
 proc
 push_p_c 0
 call @{p}_full
 jzer @{p}_give_ok
 push_c {MSG_BOXFULL}
 push_p_c $script/field_event.dat
 push_p_c 16
 call @{p}_tell
 zero_pri
 retn
{p}_give_ok:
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
 push_p_s 32
 push_p_c 1
 push_p_c 3
 sysreq_n PG_WordSetRegister 32
 push_c {MSG_POKEGET}
 push_p_c 8
 call @{p}_say
 push_p_c 0
 call @{p}_finish
 sysreq_n MsgWinClose 0
 push_p_s 24
 sysreq_n PokePartyAddMember 8
 push_p_s 40
 sysreq_n FlagSet 8
 sysreq_n ExtraMsgUnload 0
 const_p_pri 1
 retn
"""


def offer(p, tag, gift, species, flag, msgfile, question, extra_guard=''):
    return f"""
{extra_guard}
 push_c {flag}
 sysreq_n FlagGet 8
 jnz @{p}_{tag}_skip
 push_c {question}
 push_p_c ${msgfile}
 push_p_c 16
 call @{p}_ask
 jzer @{p}_{tag}_skip
 push_c {flag}
 push_p_c {species}
 push_c {gift}
 push_p_c 24
 call @{p}_give
{p}_{tag}_skip:
"""


def hook_stub(p, name, orig):
    return f"""
{p}_{name}:
 proc
 push_p_c 0
 call @0x{orig:X}
 push_p_c 0
 call @{p}_{name}_offer
 zero_pri
 retn
"""
