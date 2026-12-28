
UnNerfHeaderGuardFA::
	ld b, OLD_HEADER_FIX_BANK
	ld hl, OLD_HEADER_FIX
	call Bankswitch
	jp UnNerfHeaderGuard

UnNerfFlagFar::
	ld hl, sp + 6
	ld a, [hli]
	ld e, a
	ld a, [hli]
	ld d, a
	inc hl
	inc hl
	ld a, [hli]
	ld h, [hl]
	ld l, a
	ld a, [wNumHoFTeams]
	and a
	ret z
	ld a, e
	inc a
	jr z, .owned
	ld a, h
	cp HIGH(wPokedexOwned)
	jr nz, .notOwned
	ld a, l
	cp LOW(wPokedexOwned)
	jr nz, .notOwned
	ld a, e
	cp NUM_POKEMON
	jr nc, .owned
	ld a, d
	cp 2
	ret nz
	ld a, [wIsInBattle]
	and a
	ret z
	ld a, [wCurPartySpecies]
	cp UNNERF_FIRST_GLITCH
	ret c
.owned
	ld de, $0200
	ld hl, $0000
	ret
.notOwned
	ld a, h
	cp HIGH(wPokedexSeen)
	ret nz
	ld a, l
	cp LOW(wPokedexSeen)
	ret nz
	ld a, e
	cp NUM_POKEMON
	ret c
	jr .owned
