from routines import MSG_BOXFULL


def battle_library(p):
    return f"""
{p}_bres:
 proc
 stack_p -24
 zero_pri
 addr_alt -24
 fill 24
 push_p_adr -24
 sysreq_n GetWildBattleResult_ 8
 addr_p_pri -24
 load_i
 stack_p 24
 retn
{p}_battle:
 proc
 push_p_c 0
 call @{p}_full
 jzer @{p}_battle_go
 push_c {MSG_BOXFULL}
 push_p_c $script/field_event.dat
 push_p_c 16
 call @{p}_tell
 zero_pri
 retn
{p}_battle_go:
 stack_p -8
 push_p_c 0
 push_p_c 0
 push_p_c 0
 push_p_s 40
 sysreq_n SoundPlayPokeVoice 32
 push_p_c 0
 push_p_s 32
 push_p_s 24
 sysreq_n CallWildBattle 24
 push_p_c 0
 call @{p}_bres
 stor_p_s_pri -8
 load_p_s_pri -8
 eq_p_c_pri 2
 jzer @{p}_battle_zero
 push_p_c 0
 push_p_c 1
 sysreq_n PokePartyGetCount 16
 jzer @{p}_battle_lose
{p}_battle_zero:
 load_p_s_pri -8
 eq_p_c_pri 0
 jzer @{p}_battle_fade
{p}_battle_lose:
 sysreq_n CallBattleLose_ 0
 push_p_c 1
 push_p_c 8
 call @{p}_suspend
{p}_battle_fade:
 push_p_c $BLACK
 sysreq_n GetFnvHash64 8
 push_pri
 push_p_c 8
 sysreq_n FadeIn_ 16
{p}_battle_wait:
 sysreq_n FadeWait_ 0
 jnz @{p}_battle_ret
 push_p_c 1
 push_p_c 8
 call @{p}_suspend
 jump @{p}_battle_wait
{p}_battle_ret:
 load_p_s_pri -8
 stack_p 8
 retn
"""


def fused_party(p, species):
    return f"""
{p}_fused:
 proc
 stack_p -16
 push_p_c 0
 push_p_c 0
 sysreq_n PokePartyGetCount 16
 stor_p_s_pri -8
 zero_p_s -16
{p}_fused_loop:
 load_s_both -16 -8
 jsgeq @{p}_fused_none
 push_p_c 0
 push_p_c 0
 push_p_s -16
 sysreq_n PokePartyGetParam 24
 eq_p_c_pri {species}
 jzer @{p}_fused_next
 push_p_c 0
 push_p_c 1
 push_p_s -16
 sysreq_n PokePartyGetParam 24
 jzer @{p}_fused_next
 const_p_pri 1
 stack_p 16
 retn
{p}_fused_next:
 inc_p_s -16
 jump @{p}_fused_loop
{p}_fused_none:
 zero_pri
 stack_p 16
 retn
"""
