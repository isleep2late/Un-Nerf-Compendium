DEF BALL_PICTURE EQU SPRITE_POKE_BALL
DEF BALL_MOVE1 EQU STAY
DEF BALL_MOVE2 EQU NONE

UnNerfMapEntry::
	callfar MarkTownVisitedAndLoadMissableObjects
	ld a, [wNumHoFTeams]
	and a
	ret z
	ld a, [wCurMap]
	ld c, a
	ld hl, UnNerfBallList
.list
	ld a, [hli]
	cp $ff
	jr z, .regen
	cp c
	ld a, [hli]
	ld b, a
	ld a, [hli]
	jr nz, .list
	ld e, a
	push hl
	ld hl, wMissableObjectList
.end
	ld a, [hli]
	inc a
	jr z, .append
	inc hl
	jr .end
.append
	dec hl
	ld a, b
	ld [hli], a
	ld a, e
	ld [hli], a
	ld [hl], $ff
	pop hl
	jr .list
.regen
	ld a, [wd72e]
	bit 5, a
	ret nz
	ld hl, UnNerfRegenToggles
	ld de, wMissableObjectFlags
	call UnNerfRegenApply
	ld hl, UnNerfRegenEvents
	ld de, wEventFlags
	call UnNerfRegenApply
	ld hl, UnNerfRegenEventsHigh
	ld de, wEventFlags + $100
	call UnNerfRegenApply
	ld hl, UnNerfRegenHidden
	ld de, wObtainedHiddenItemsFlags
	call UnNerfRegenApply
	ld a, c
	cp SILPH_CO_7F
	jr nz, .notSilph7F
	ld hl, wd72e
	res 0, [hl]
.notSilph7F
	ld a, c
	cp ROUTE_22
	ret nz
	ld hl, wMissableObjectFlags + HS_ROUTE_22_RIVAL_2 / 8
	set HS_ROUTE_22_RIVAL_2 % 8, [hl]
	ret

UnNerfRegenApply:
	ld a, [hli]
	cp $ff
	ret z
	cp c
	jr nz, .skip
	push de
	ld a, [hli]
	add e
	ld e, a
	adc d
	sub e
	ld d, a
	ld a, [de]
	and [hl]
	ld [de], a
	pop de
	inc hl
	jr UnNerfRegenApply
.skip
	inc hl
	inc hl
	jr UnNerfRegenApply

UnNerfLoadWildData::
	call UnNerfBallMapLoad
	farjp LoadWildData

UnNerfBallMapLoad:
	ld a, [wNumHoFTeams]
	and a
	ret z
	ld a, [wCurMap]
	ld c, a
	ld hl, UnNerfBallTexts
	call UnNerfApplyWrites
	ld a, [wd72e]
	bit 5, a
	ret nz
	ld hl, UnNerfBallSprites
.row
	ld a, [hli]
	cp $ff
	ret z
	cp c
	ld a, [hli]
	ld b, [hl]
	inc hl
	jr nz, .skip
	ld e, a
	ld a, [wNumSprites]
	cp e
	ret nz
	jr UnNerfWriteList
.skip
	ld a, b
	add a
	add b
	ld e, a
	ld d, 0
	add hl, de
	jr .row

UnNerfApplyWrites:
	ld a, [hli]
	cp $ff
	ret z
	ld b, [hl]
	inc hl
	cp c
	jr z, UnNerfWriteList
	ld a, b
	add a
	add b
	ld e, a
	ld d, 0
	add hl, de
	jr UnNerfApplyWrites

UnNerfWriteList:
	ld a, [hli]
	ld e, a
	ld a, [hli]
	ld d, a
	ld a, [hli]
	ld [de], a
	dec b
	jr nz, UnNerfWriteList
	ret
