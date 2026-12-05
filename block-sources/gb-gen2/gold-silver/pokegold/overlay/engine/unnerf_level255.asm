IF DEF(UNC_LEVEL255)
SECTION "UnNerf Level 255 Home", ROM0[$0063]

UnNerfMaxLevelA::
	ld a, [wBaseGrowthRate]
	cp GROWTH_MEDIUM_SLOW
	jr z, .mediumSlow
	cp GROWTH_SLOW
	ld a, 255
	ret nz
	ld a, 237
	ret
.mediumSlow
	ld a, 245
	ret

UnNerfLevelPastCap::
	call UnNerfMaxLevelA
	inc a
	cp d
	ret

UnNerfMaxLevelExp::
	call UnNerfMaxLevelA
	ld d, a
	farcall CalcExpAtLevel
	ret

UnNerfBattleMonVsCap::
	push hl
	push bc
	ld a, [wCurPartyMon]
	ld c, a
	ld b, 0
	ld hl, wPartySpecies
	add hl, bc
	ld a, [hl]
	ld [wCurSpecies], a
	call GetBaseData
	call UnNerfMaxLevelA
	ld b, a
	ld a, [wBattleMonLevel]
	cp b
	pop bc
	pop hl
	ret

UnNerfExpBarEntry::
	call UnNerfMaxLevelA
	cp b
	jr z, .empty
	jr c, .empty
	pop hl
	push de
	ld d, b
	push de
	jp hl
.empty
	pop hl
	ld b, 0
	ret

UnNerfTempMonNextLevel::
	push bc
	ld b, a
	call UnNerfMaxLevelA
	cp b
	ld a, b
	jr z, .done
	jr c, .done
	inc a
	ld [wTempMonLevel], a
.done
	pop bc
	ret

UnNerfTempMonExpToNext::
	push bc
	ld a, [wTempMonLevel]
	ld b, a
	call UnNerfMaxLevelA
	cp b
	jr z, .max
	jr c, .max
	ld a, b
	inc a
	ld d, a
	pop bc
	farcall CalcExpAtLevel
	scf
	ret
.max
	pop bc
	and a
	ret

UnNerfLevelVsCapHL::
	push bc
	call UnNerfMaxLevelA
	ld b, a
	ld a, [hl]
	cp b
	pop bc
	ret

UnNerfExpCarry::
	ld [hl], a
	ret nc
	dec hl
	inc [hl]
	ret nz
	ld a, $ff
	ld [hli], a
	ld [hli], a
	ld [hl], a
	ret

UnNerfPsywaveLevel::
	srl a
	add b
	ret nc
	ld a, $ff
	ret
UnNerfLevel255HomeEnd::
	ASSERT UnNerfLevel255HomeEnd <= $0100

SECTION "UnNerf Exp Eight Digits", ROMX, BANK[$14], ALIGN[4]

UnNerfPrintExp8::
	ld hl, wTempMonExp
	ld a, [hli]
	ld b, a
	ld a, [hli]
	ld c, a
	ld a, [hl]
	sub LOW(10000000)
	ld e, a
	ld a, c
	sbc HIGH(10000000)
	ld d, a
	ld a, b
	sbc LOW(10000000 >> 16)
	jr c, .seven_digits
	ld [wExpToNextLevel], a
	ld a, d
	ld [wExpToNextLevel + 1], a
	ld a, e
	ld [wExpToNextLevel + 2], a
	hlcoord 12, 10
	ld [hl], "1"
	inc hl
	ld de, wExpToNextLevel
	lb bc, PRINTNUM_LEADINGZEROS | 3, 7
	jp PrintNum
.seven_digits
	hlcoord 13, 10
	ld de, wTempMonExp
	lb bc, 3, 7
	jp PrintNum
	ASSERT BANK(UnNerfPrintExp8) == BANK(StatsScreenInit)
ENDC
