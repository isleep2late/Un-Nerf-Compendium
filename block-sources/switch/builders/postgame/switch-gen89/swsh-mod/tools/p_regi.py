from hookcommon import install

SCRIPT = 'init_z_d0811'
F_REDEN = -6930916138724692942
F_REDRA = -6939524215260253836
W_PATTERN = -590372160777702502
W_D0811 = -4039572110048678604


def apply(amx):
    p = 'rg'
    b = f"""
 push_c {W_PATTERN}
 sysreq_n WorkGet 8
 eq_p_c_pri 1
 jzer @{p}_two
 push_c {F_REDEN}
 sysreq_n FlagGet 8
 jzer @{p}_end
 push_c {F_REDRA}
 sysreq_n FlagGet 8
 jnz @{p}_end
 jump @{p}_reset
{p}_two:
 push_c {W_PATTERN}
 sysreq_n WorkGet 8
 eq_p_c_pri 2
 jzer @{p}_end
 push_c {F_REDRA}
 sysreq_n FlagGet 8
 jzer @{p}_end
 push_c {F_REDEN}
 sysreq_n FlagGet 8
 jnz @{p}_end
{p}_reset:
 push_p_c 0
 push_c {W_PATTERN}
 sysreq_n WorkSet 16
 push_p_c 0
 push_c {W_D0811}
 sysreq_n WorkSet 16
"""
    a = install(amx, p, 0x148, 0x210, b, needs_library=False)
    return [f'{SCRIPT}: zone init case 0x0 CALL 0x148 -> 0x{a:X} (original 0x210, then re-arm the Split-Decision Ruins for the Regi not yet caught)']
