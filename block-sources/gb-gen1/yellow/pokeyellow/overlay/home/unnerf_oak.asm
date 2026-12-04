SECTION "UnNerf Oak Faint Check", ROM0[$3fef]

UnNerfOakFaintCheck:
	ld a, [wEventFlags + EVENT_UNNERF_OAK_BATTLE / 8]
	bit EVENT_UNNERF_OAK_BATTLE % 8, a
	jp z, OverworldLoopLessDelay.noFaintCheck
	jp OverworldLoopLessDelay.unNerfFaintCheck
