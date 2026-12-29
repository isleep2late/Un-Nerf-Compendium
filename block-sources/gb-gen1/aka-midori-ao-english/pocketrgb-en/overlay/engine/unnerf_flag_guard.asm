UnNerfFlagGuard:
	ld a, [wNumHoFTeams]
	and a
	jr z, .native
	ld a, c
	inc a
	jr z, .owned
	ld a, h
	cp HIGH(wPokedexOwned)
	jr nz, .notOwned
	ld a, l
	cp LOW(wPokedexOwned)
	jr nz, .notOwned
	ld a, c
	cp NUM_POKEMON
	jr nc, .owned
	ld a, b
	cp 2
	jr nz, .native
	ld a, [wIsInBattle]
	and a
	jr z, .native
	ld a, [wcf91]
	cp $bf
	jr c, .native
.owned
	ld c, 1
	ret
.notOwned
	ld a, h
	cp HIGH(wPokedexSeen)
	jr nz, .native
	ld a, l
	cp LOW(wPokedexSeen)
	jr nz, .native
	ld a, c
	cp NUM_POKEMON
	jr nc, .owned
.native
	push hl
	push de
	push bc
	jp FlagAction.unNerfAfterPush
