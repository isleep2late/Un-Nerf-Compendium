from routines import library, hook_stub


def install(amx, p, call_at, orig, offer_body, needs_library=True):
    amx.expect(call_at - 8, 'OP_PUSH_P_C', None)
    amx.expect(call_at, 'OP_CALL')
    if call_at + amx.cell(call_at + 8) != orig:
        raise ValueError('call at 0x%X does not target 0x%X' % (call_at, orig))
    body = library(p) if needs_library else ''
    body += hook_stub(p, 'hook', orig)
    body += f"""
{p}_hook_offer:
 proc
{offer_body}
{p}_end:
 zero_pri
 retn
"""
    amx.append(body)
    amx.retarget(call_at, f'{p}_hook')
    return amx.labels[f'{p}_hook']
