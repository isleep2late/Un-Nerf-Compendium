UnNerfOakLabFaintCheck::
	ld a, [wNumHoFTeams]
	and a
	jp z, OverworldLoopLessDelay.noFaintCheck
	jp OverworldLoopLessDelay.faintCheck

UnNerfLoadTileBlockMap::
	call LoadTileBlockMap
	farjp UnNerfMapBlocks

UnNerfCheckSSAnneLeft::
	ld a, [wNumHoFTeams]
	and a
	jr z, .native
	xor a
	ret
.native
	CheckEvent EVENT_SS_ANNE_LEFT
	ret
