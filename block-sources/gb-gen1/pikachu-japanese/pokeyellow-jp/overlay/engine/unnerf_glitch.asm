UnNerfGlitchPick:
	ld hl, UnNerfGlitchTable
	ld c, 0
.count
	ld a, [hli]
	inc hl
	cp -1
	jr z, .counted
	call UnNerfGlitchOwned
	jr z, .count
	inc c
	jr .count
.counted
	ld a, c
	and a
	jr nz, .pick
	scf
	ret
.pick
	call Random
	ld hl, 0
	call .scale
	ld l, h
	ld h, 0
	ldh a, [hRandomSub]
	call .scale
	ld c, h
	ld hl, UnNerfGlitchTable
.find
	ld a, [hli]
	inc hl
	call UnNerfGlitchOwned
	jr z, .find
	ld a, c
	and a
	jr z, .found
	dec c
	jr .find
.found
	dec hl
	dec hl
	ld a, [hl]
	ld [wCurPartySpecies], a
	ld [wEnemyMonSpecies2], a
	ld a, UNNERF_BAY_LEVEL
	ld [wCurEnemyLevel], a
	jp UnNerfWildHook.repel

.scale
	ld e, a
	ld d, 0
	ld b, c
.scaleLoop
	add hl, de
	dec b
	jr nz, .scaleLoop
	ret

UnNerfGlitchOwned:
	push hl
	push bc
	ld [wPokedexNum], a
	predef IndexToPokedex
	ld a, [wPokedexNum]
	and a
	jr z, .missingNo
	dec a
	ld c, a
	ld b, FLAG_TEST
	ld hl, wPokedexOwned
	predef FlagActionPredef
	ld a, c
	jr .done
.missingNo
	inc a
.done
	pop bc
	pop hl
	and a
	ret

UnNerfGlitchReal:
	ld c, a
	ld hl, UnNerfGlitchTable
.loop
	ld a, [hli]
	cp -1
	jr z, .no
	cp c
	ld a, [hli]
	ret z
	jr .loop
.no
	scf
	ret

UnNerfGlitchMoves:
	ld a, [wEnemyMonSpecies]
	call UnNerfGlitchReal
	ret c
	ld b, a
	ld a, [wCurPartySpecies]
	push af
	ld a, b
	ld [wCurPartySpecies], a
	ld hl, wMonHMoves
	ld de, wEnemyMonMoves
	ld b, NUM_MOVES
.copy
	ld a, [hli]
	ld [de], a
	inc de
	dec b
	jr nz, .copy
	ld de, wEnemyMonMoves
	predef WriteMonMoves
	pop af
	ld [wCurPartySpecies], a
	and a
	ret

UnNerfGlitchCatchMoves:
	ld a, [wCurPartySpecies]
	call UnNerfGlitchReal
	ret c
	ld hl, wEnemyMonMoves
	ld b, NUM_MOVES
.copy
	ld a, [hli]
	ld [de], a
	inc de
	dec b
	jr nz, .copy
	and a
	ret

UnNerfGlitchWild::
	ld a, [wCurOpponent]
	and a
	ret nz
	ld a, [wCurEnemyLevel]
	cp UNNERF_BAY_LEVEL
	jr nz, .no
	call UnNerfAreaLookupPos
	ret nc
	ld de, UNNERF_AREA_KIND
	add hl, de
	bit UNNERF_LIST_GLITCH_BIT, [hl]
	jr z, .no
	scf
	ret
.no
	and a
	ret

UnNerfGlitchTable:
	unnerf_glitch_mon $e9, NIDORINO
	unnerf_glitch_mon $ec, PIDGEOTTO
	unnerf_glitch_mon $f4, PIDGEOTTO
	unnerf_glitch_mon $da, FEAROW
	unnerf_glitch_mon $e8, SEAKING
	unnerf_glitch_mon $f0, CHARIZARD
	unnerf_glitch_mon $f5, SNORLAX
	unnerf_glitch_missingno UNNERF_MISSINGNO
	db -1
