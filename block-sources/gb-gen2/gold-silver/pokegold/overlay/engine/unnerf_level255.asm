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
ENDC
