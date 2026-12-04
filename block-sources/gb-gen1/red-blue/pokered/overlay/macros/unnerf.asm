MACRO unnerf_special_move
	bit 0, c
	ret z
	ld a, [wCurPartySpecies]
	ld b, a
	ld a, c
	swap a
	and 3
	ld c, a
	push de
	ld hl, .Table
	ld d, 0
.count
	ld a, [hli]
	cp -1
	jr z, .counted
	cp b
	jr nz, .skip
	inc d
.skip
	inc hl
	jr .count
.counted
	ld a, d
	and a
	jr z, .none
	ld a, c
.mod
	cp d
	jr c, .picked
	sub d
	jr .mod
.picked
	ld c, a
	ld hl, .Table
.find
	ld a, [hli]
	cp b
	jr nz, .next
	ld a, c
	and a
	jr z, .found
	dec c
.next
	inc hl
	jr .find
.found
	ld c, [hl]
	pop hl
	ld b, NUM_MOVES
.slot
	ld a, [hl]
	cp c
	ret z
	and a
	jr z, .write
	dec b
	jr z, .write
	inc hl
	jr .slot
.write
	ld [hl], c
	ret
.none
	pop de
	ret

.Table:
	db SPEAROW, SONICBOOM
	db NIDORAN_F, LOVELY_KISS
	db NIDORAN_M, LOVELY_KISS
	db ODDISH, LEECH_SEED
	db PSYDUCK, PETAL_DANCE
	db PSYDUCK, TRI_ATTACK
	db POLIWAG, GROWTH
	db POLIWAG, LOVELY_KISS
	db MACHOP, THRASH
	db BELLSPROUT, LOVELY_KISS
	db TENTACOOL, CONFUSE_RAY
	db PONYTA, LOW_KICK
	db DODUO, LOW_KICK
	db MAGNEMITE, AGILITY
	db VOLTORB, AGILITY
	db ONIX, SHARPEN
	db DROWZEE, AMNESIA
	db CUBONE, FURY_ATTACK
	db LICKITUNG, DOUBLESLAP
	db HORSEA, HAZE
	db GOLDEEN, SWORDS_DANCE
	db SCYTHER, SONICBOOM
	db PINSIR, ROCK_THROW
	db TAUROS, QUICK_ATTACK
	db MAGIKARP, BUBBLE
	db LAPRAS, BITE
	db EEVEE, GROWTH
	db OMANYTE, ROCK_THROW
	db KABUTO, ROCK_THROW
	db AERODACTYL, ROCK_THROW
	db SNORLAX, LOVELY_KISS
	db SNORLAX, SPLASH
	db DRATINI, HYDRO_PUMP
	db -1
ENDM
