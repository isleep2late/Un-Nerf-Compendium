IF DEF(UNC_LEVEL255)
SECTION "UnNerf Level 255 Home", ROM0[$00e3]

UnNerfLevelTimesTwo::
	ld a, e
	add a
	jr nc, .noCarry
	ld [hl], 1
.noCarry
	push af
	ld a, [wCriticalHitOrOHKO]
	and a
	jr z, .noCrit
	pop af
	add a
	rl [hl]
	push af
.noCrit
	pop af
	inc hl
	ld [hli], a
	ret

UnNerfPsywaveLevel::
	srl a
	add b
	ret nc
	ld a, $ff
	ret
UnNerfLevel255BattleEnd::
	DEF UNC_L255_HOME_ACTUAL = @ - UnNerfLevelTimesTwo
	ASSERT UNC_L255_HOME_ACTUAL == $100 - $e3, "home size {d:UNC_L255_HOME_ACTUAL}"

SECTION "UnNerf Level 255", ROMX[$410c], BANK[$3b]

UnNerfMaxLevelA:
	push hl
	push bc
	ld a, [wMonHGrowthRate]
	ld c, a
	ld b, 0
	ld hl, UnNerfMaxLevels
	add hl, bc
	ld a, [hl]
	pop bc
	pop hl
	ret

UnNerfMaxLevels:
	db 255
	db 255
	db 255
	db 245
	db 255
	db 237

UnNerfCalcLevelFromExperience::
	ld a, [wLoadedMonSpecies]
	ld [wCurSpecies], a
	call GetMonHeader
	ld d, 1
.loop
	call UnNerfMaxLevelA
	cp d
	ret z
	inc d
	callfar CalcExperience
	ld hl, wLoadedMonExp + 2
	ldh a, [hExperience + 2]
	ld c, a
	ld a, [hld]
	sub c
	ldh a, [hExperience + 1]
	ld c, a
	ld a, [hld]
	sbc c
	ldh a, [hExperience]
	ld c, a
	ld a, [hl]
	sbc c
	jr nc, .loop
	dec d
	ret

UnNerfMaxLevelExp::
	call UnNerfMaxLevelA
	ld d, a
	ld hl, CalcExperience
	ld b, BANK(CalcExperience)
	jp Bankswitch

UnNerfAddExp::
	ld hl, sp + 6
	ld a, [hli]
	ld h, [hl]
	ld l, a
	ld b, [hl]
	ldh a, [hQuotient + 3]
	ld [wExpAmountGained + 1], a
	add b
	ld [hld], a
	ld b, [hl]
	ldh a, [hQuotient + 2]
	ld [wExpAmountGained], a
	adc b
	ld [hld], a
	ret nc
	inc [hl]
	ret nz
	ld a, $ff
	ld [hli], a
	ld [hli], a
	ld [hl], a
	ret

UnNerfRareCandy::
	ld hl, sp + 6
	ld a, [hli]
	ld h, [hl]
	ld l, a
	ld bc, MON_LEVEL
	add hl, bc
	push de
	call UnNerfMaxLevelA
	ld e, a
	ld a, [hl]
	cp e
	jr nc, .noEffect
	inc a
	ld [hl], a
	ld [wCurEnemyLevel], a
	ld d, a
	push hl
	callfar CalcExperience
	pop hl
	pop de
	scf
	ret
.noEffect
	pop de
	and a
	ret

UnNerfStatusNextLevel::
	call UnNerfMaxLevelA
	ld b, a
	ld a, [wLoadedMonLevel]
	cp b
	ret nc
	inc a
	ld [wLoadedMonLevel], a
	ret

UnNerfExpToNextLevel::
	call UnNerfMaxLevelA
	ld b, a
	ld a, [wLoadedMonLevel]
	cp b
	ret nc
	inc a
	ld d, a
	callfar CalcExperience
	scf
	ret
UnNerfLevel255End::
	DEF UNC_L255_MAIN_ACTUAL = @ - UnNerfMaxLevelA
	ASSERT UNC_L255_MAIN_ACTUAL == UNC_L255_MAIN_SIZE, "size {d:UNC_L255_MAIN_ACTUAL}"
ENDC
