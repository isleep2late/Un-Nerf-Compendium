UnNerfBTAutoLevel:
	ldh a, [rWBK]
	push af
	ld a, BANK(wBTChoiceOfLvlGroup)
	ldh [rWBK], a
	ld a, [wBTChoiceOfLvlGroup]
	ld c, a
	pop af
	ldh [rWBK], a
	ld a, c
	add a
	ld b, a
	add a
	add a
	add b
.set_level ; FACILITY255 enters here with a = 255
	ld [wCurPartyLevel], a
	xor a
	ld [wCurPartyMon], a
.loop
	ld hl, wPartyCount
	ld a, [wCurPartyMon]
	cp [hl]
	ret nc
	ld a, MON_SPECIES
	call GetPartyParamLocation
	ld a, [hl]
	ld [wCurSpecies], a
	call GetBaseData
	ld a, MON_LEVEL
	call GetPartyParamLocation
	ld a, [wCurPartyLevel]
	ld [hl], a
	ld a, MON_MAXHP
	call GetPartyParamLocation
	ld d, h
	ld e, l
	ld a, MON_STAT_EXP - 1
	call GetPartyParamLocation
	ld b, TRUE
	predef CalcMonStats
	ld hl, wCurPartyMon
	inc [hl]
	jr .loop
