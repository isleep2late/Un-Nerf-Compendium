SECTION "Maps", ROMX

INCLUDE "data/maps/scenes.asm"
INCLUDE "data/maps/maps.asm"
INCLUDE "data/maps/attributes.asm"


INCLUDE "data/maps/blocks.asm"


INCLUDE "data/maps/scripts.asm"


IF DEF(UNC_POSTGAME)
INCLUDE "data/maps/unnerf_stubs.asm"


ENDC
INCLUDE "data/maps/unnerf_starters.asm"
