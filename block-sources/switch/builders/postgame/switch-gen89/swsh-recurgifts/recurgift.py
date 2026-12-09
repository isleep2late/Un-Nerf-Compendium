from routines import library


def install(amx, p, call_at, orig, state, q, msgfile, gift, species):
    amx.expect(call_at - 8, 'OP_PUSH_P_C', None)
    amx.expect(call_at, 'OP_CALL')
    assert call_at + amx.cell(call_at + 8) == orig
    lib = library(p).replace(f' push_p_s 40\n sysreq_n FlagSet 8\n', '')
    assert 'FlagSet' not in lib
    amx.append(lib + f"""
{p}_hook:
 proc
 stack_p -8
{state}
 stor_p_s_pri -8
 push_p_c 0
 call @0x{orig:X}
 load_p_s_pri -8
 jzer @{p}_out
 push_p_c 0
 call @{p}_offer
{p}_out:
 stack_p 8
 zero_pri
 retn
{p}_offer:
 proc
 push_c {q}
 push_p_c ${msgfile}
 push_p_c 16
 call @{p}_ask
 jzer @{p}_end
 push_p_c {species}
 push_c {gift}
 push_p_c 16
 call @{p}_give
{p}_end:
 zero_pri
 retn
""")
    amx.retarget(call_at, f'{p}_hook')
    return amx.labels[f'{p}_hook']
