INCLUDE "constants.asm"

SECTION "scripts/RouteSilentEastLock.asm", ROMX

RouteSilentEast_ScriptLoader::
	ld a, [wYCoord]
	cp 10
	ret nz
	ld a, [wXCoord]
	cp 55
	ret nz
	jp CheckLabDoor.jump
