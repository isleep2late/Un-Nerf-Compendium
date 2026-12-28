DEF UNNERF_FIRST_GLITCH EQU $bf
DEF UNNERF_EMPTY_LEARNSET_MON EQU $1f

UnNerfGlitchSlot:
	cp UNNERF_FIRST_GLITCH
	ccf
	ret nc
	ld b, a
	ld a, [wNumHoFTeams]
	and a
	ld a, b
	ret z
	scf
	ret

UnNerfEvoPtr::
	ld a, [wEvoOldSpecies]
	call UnNerfGlitchSlot
	jr nc, UnNerfLearnPtr.entry
	ld a, UNNERF_EMPTY_LEARNSET_MON
	jr UnNerfLearnPtr.entry

UnNerfLearnPtr::
	ld a, [wCurPartySpecies]
	call UnNerfGlitchSlot
	jr nc, .entry
	ld c, a
	ld hl, UnNerfGlitchLearn
.find
	ld a, [hli]
	and a
	jr z, .none
	cp c
	ld a, [hli]
	jr nz, .find
	jr .entry
.none
	ld a, UNNERF_EMPTY_LEARNSET_MON
.entry
	dec a
	ld c, a
	ld b, 0
	ld hl, EvosMovesPointerTable
	add hl, bc
	add hl, bc
	ret

UnNerfMonName::
	ld a, [wNamedObjectIndex]
	call UnNerfGlitchSlot
	ld hl, wNameBuffer
	jr nc, .done
	ld a, [hl]
	cp $50
	jr nz, .scan
	ld a, $e6
	ld [hli], a
	ld [hl], $50
	jr .done
.scan
	ld c, UNNERF_NAME_LENGTH
.loop
	ld a, [hl]
	cp $50
	jr z, .done
	cp $60
	jr nc, .good
IF UNNERF_KANA
	and a
	jr z, .bad
	cp $49
	jr c, .good
.bad
ENDC
	ld [hl], $e6
.good
	inc hl
	dec c
	jr nz, .loop
.done
	ld hl, wNameBuffer + UNNERF_NAME_LENGTH
	ld [hl], $50
	ld de, wNameBuffer
	ret

UnNerfHeaderGuard::
	ld a, [wCurSpecies]
	ld [wMonHIndex], a
	ld a, [wNumHoFTeams]
	and a
	ret z
	ld a, [wMonHSpriteDim]
	ld e, a
	call UnNerfClampDim
	ld a, e
	ld [wMonHSpriteDim], a
	ld a, [wPokedexNum]
	dec a
	cp NUM_POKEMON
	ret c
	ld hl, wMonHTypes
	call .type
	call .type
	ld a, [wMonHGrowthRate]
	cp 6
	ret c
	xor a
	ld [wMonHGrowthRate], a
	ret
.type
	ld a, [hli]
	cp $09
	ret c
	cp $14
	jr c, .bad
	cp $1b
	ret c
.bad
	dec hl
	xor a
	ld [hli], a
	ret

UnNerfClampDim::
	ld a, [wNumHoFTeams]
	and a
	ret z
	ld a, e
	call .nibble
	swap a
	call .nibble
	swap a
	ld e, a
	ret
.nibble
	ld d, a
	and $0f
	jr nz, .notZero
	inc a
.notZero
	cp 8
	jr c, .fits
	ld a, 7
.fits
	xor d
	and $0f
	xor d
	ret

UnNerfGlitchExp::
	ld a, [wNumHoFTeams]
	and a
	jr z, .native
	ld a, d
	dec a
	jr nz, .notOne
	ld a, [wCurSpecies]
	cp UNNERF_FIRST_GLITCH
	jr c, .native
	xor a
	ldh [hExperience], a
	ldh [hExperience + 1], a
	ldh [hExperience + 2], a
	ret
.notOne
	ld a, [wMonHGrowthRate]
	ld b, 245
	cp 3
	jr z, .cap
	ld b, 237
	cp 5
	jr nz, .native
.cap
	ld a, d
	cp b
	jr c, .native
	ld d, b
.native
	ld b, BANK(CalcExperience)
	ld hl, CalcExperience
	jp Bankswitch

UnNerfDexSeenGuard::
	call UnNerfDexHigh
	jr nc, .skip
	ld b, BANK(UnNerfDexSeen)
	ld hl, UnNerfDexSeen
	jp Bankswitch
.skip
	ld a, 1
	and a
	ret

UnNerfDexAddPartyGuard::
	call UnNerfDexHigh
	jr nc, .skip
	ld b, BANK(UnNerfDexAddParty)
	ld hl, UnNerfDexAddParty
	jp Bankswitch
.skip
	ld a, 1
	and a
	ret

UnNerfDexAddEnemyGuard::
	call UnNerfDexHigh
	jr nc, .skip
	ld b, BANK(UnNerfDexAddEnemy)
	ld hl, UnNerfDexAddEnemy
	jp Bankswitch
.skip
	ld a, 1
	and a
	ret

UnNerfDexCatchGuard::
	call UnNerfDexHigh
	jr nc, .owned
	ld b, BANK(UnNerfDexCatch)
	ld hl, UnNerfDexCatch
	call Bankswitch
	push af
	ld a, [wCurPartySpecies]
	call UnNerfGlitchSlot
	jr c, .glitch
	pop af
	ret
.glitch
	pop af
.owned
	ld a, 1
	and a
	ret

UnNerfDexHigh:
	ld a, [wNumHoFTeams]
	and a
	scf
	ret z
	ld a, [wPokedexNum]
	cp NUM_POKEMON + 1
	ret

UnNerfSpriteDimPJ::
	jp UnNerfClampDim
