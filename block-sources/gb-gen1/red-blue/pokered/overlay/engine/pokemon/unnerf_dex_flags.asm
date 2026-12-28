UnNerfDexFlagAction::
	ld a, [wNumHoFTeams]
	and a
	jp z, FlagAction
	ld a, c
	cp NUM_POKEMON
	ld a, b
	jr nc, .skip
	cp FLAG_TEST
	jp nz, FlagAction
	ld a, [wCurPartySpecies]
	cp $bf
	jp c, FlagAction
.owned
	ld c, 1
	ret
.skip
	cp FLAG_TEST
	ret nz
	jr .owned
	ds 15, 0
