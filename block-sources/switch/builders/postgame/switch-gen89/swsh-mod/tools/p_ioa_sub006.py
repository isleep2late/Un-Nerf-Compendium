from hookcommon import install
import p_ioa_0080 as base

SCRIPT = 'rigel1_sub_event_006'


def apply(amx):
    a = install(amx, 'ib', 0xA7D0, 0xA910, base.body('ib'))
    return [f'{SCRIPT}: Honey talk (Watt menu) case 0x707874f15fca7a0a CALL 0xA7D0 -> 0x{a:X} (original 0xA910, then the other of Bulbasaur/Squirtle)']
