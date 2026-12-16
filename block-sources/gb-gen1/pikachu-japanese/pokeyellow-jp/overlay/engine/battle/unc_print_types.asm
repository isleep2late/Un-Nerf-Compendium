PrintLoadedMonType:
	hlcoord 15, 10
	push hl
	ld a, [wLoadedMonType1]
	call PrintType
	ld a, [wLoadedMonType1]
	ld b, a
	ld a, [wLoadedMonType2]
	cp b
	pop hl
	jp z, EraseType2Text
	ld bc, SCREEN_WIDTH * 2
	add hl, bc
	jp PrintType
