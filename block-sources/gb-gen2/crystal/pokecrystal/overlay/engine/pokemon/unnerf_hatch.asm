UnNerfHatchStats:
	predef CalcMonStats
	ld a, MON_SPECIES
	call GetPartyParamLocation
	ld c, [hl]
	ld a, MON_MOVES
	call GetPartyParamLocation
	ld d, h
	ld e, l
	farcall UnNerfSpecialMove
	ld a, MON_MOVES
	call GetPartyParamLocation
	push hl
	ld a, MON_PP
	call GetPartyParamLocation
	ld d, h
	ld e, l
	pop hl
	predef_jump FillPP
