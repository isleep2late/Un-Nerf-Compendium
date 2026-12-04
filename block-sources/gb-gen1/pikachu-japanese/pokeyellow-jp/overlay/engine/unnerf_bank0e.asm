UnNerfMonHeaderAddr::
	ld hl, BaseStats
	call AddNTimes
	ld a, [wCurSpecies]
	cp UNNERF_MISSINGNO
	ret nz
	ld a, [wNumHoFTeams]
	and a
	ret z
	ld hl, UnNerfMissingNoHeader
	ret

UnNerfMissingNoHeader:
	db 0
	db 33, 136, 0, 29, 6
	db BIRD, NORMAL
	db 29
	db 143
	INCBIN "gfx/pokemon/fossil/fossilkabutops.pic", 0, 1
	dw FossilKabutopsPic, KabutopsPicBack
	db WATER_GUN, WATER_GUN, SKY_ATTACK, NO_MOVE
	db GROWTH_MEDIUM_FAST
	db 0, 0, 0, 0, 0, 0, 0
	db 0
	ASSERT @ - UnNerfMissingNoHeader == BASE_DATA_SIZE
