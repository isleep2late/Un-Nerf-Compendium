; UNC LEVEL255 (lane R1): levels up to 255; Medium Slow stops at 245 and Slow at 237, the last levels whose
; experience fits the three-byte field. Placed over the unreferenced high-home overdump bytes.
UnNerfLevel255Start:

UnNerfMaxLevelA::
	ld a, [wMonHGrowthRate]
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

UnNerfCalcLevelExp::
	call UnNerfMaxLevelA
	inc a
	cp d
	jp nz, CalcExpAtLevel
	ld a, $ff
	ldh [hQuotient + 1], a
	ldh [hQuotient + 2], a
	ldh [hQuotient + 3], a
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

UnNerfMaxLevelExp::
	call UnNerfMaxLevelA
	ld d, a
	callfar CalcExpAtLevel
	ret

UnNerfExpBarEntry::
	call UnNerfMaxLevelA
	dec a
	cp b
	jr nc, .ok
	ld b, a
.ok
	push hl
	push de
	ld d, b
	push de
	jp CalcAndPlaceExpBar.after_entry

UnNerfLevelVsCapHL::
	push bc
	call UnNerfMaxLevelA
	ld b, a
	ld a, [hl]
	cp b
	pop bc
	ret

UnNerfTempCapB::
	push de
	push hl
	ld a, [wTempMonSpecies]
	ld [wCurSpecies], a
	call GetBaseData
	call UnNerfMaxLevelA
	pop hl
	pop de
	ld b, a
	ld a, [wTempMonLevel]
	cp b
	ret

UnNerfTempMonNextLevel::
	push bc
	call UnNerfTempCapB
	jr nc, .done
	inc a
	ld [wTempMonLevel], a
.done
	pop bc
	ret

UnNerfTempMonExpToNext::
	push bc
	call UnNerfTempCapB
	pop bc
	ret nc
	inc a
	ld d, a
	callfar CalcExpAtLevel
	scf
	ret

UnNerfPsywaveLevel::
	srl a
	add b
	ret nc
	ld a, $ff
	ret

UnNerfLevel255End:
