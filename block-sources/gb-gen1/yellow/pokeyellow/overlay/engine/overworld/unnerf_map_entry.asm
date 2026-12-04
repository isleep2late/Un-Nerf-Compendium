DEF UNNERF_TOGGLE_LANCE_BALL EQU NUM_TOGGLEABLE_OBJECTS
DEF UNNERF_TOGGLE_CABIN_BALL EQU NUM_TOGGLEABLE_OBJECTS + 1
ASSERT UNNERF_TOGGLE_CABIN_BALL < $100
ASSERT UNNERF_TOGGLE_CLEFAIRY_BALL < $100

MACRO unnerf_regen_giver
	ASSERT (\2) < $100
	db \1, (\2) / 8, ~(1 << ((\2) % 8)) & $FF
ENDM

MACRO unnerf_regen_toggle
	ASSERT (\2) < NUM_TOGGLEABLE_OBJECTS
	unnerf_regen_giver \1, \2
ENDM

MACRO unnerf_regen_event
	DEF _unnerf_byte = (\2) / 8
	DEF _unnerf_mask = 0
	FOR _unnerf_i, 2, _NARG + 1
		ASSERT (\<_unnerf_i>) / 8 == _unnerf_byte
		DEF _unnerf_mask |= 1 << ((\<_unnerf_i>) % 8)
	ENDR
	ASSERT _unnerf_byte < $100
	db \1, _unnerf_byte, ~_unnerf_mask & $FF
ENDM

MACRO unnerf_regen_hidden
	ASSERT (\2) < MAX_HIDDEN_ITEMS
	db \1, (\2) / 8, ~(1 << ((\2) % 8)) & $FF
ENDM

MACRO unnerf_room_ball
	db \1, \2, \3
ENDM

MACRO unnerf_regen_mon
	ASSERT (\2) < NUM_TOGGLEABLE_OBJECTS
	db \1, \4, \3
	db (\2) / 8, ~(1 << ((\2) % 8)) & $FF
	DEF _unnerf_byte = (\5) / 8
	DEF _unnerf_mask = 0
	FOR _unnerf_i, 5, _NARG + 1
		ASSERT (\<_unnerf_i>) / 8 == _unnerf_byte
		DEF _unnerf_mask |= 1 << ((\<_unnerf_i>) % 8)
	ENDR
	dw _unnerf_byte
	db ~_unnerf_mask & $FF
ENDM

UnNerfMapEntry::
	call MarkTownVisitedAndLoadToggleableObjects
	ld a, [wCurMap]
	ld c, a
	ld hl, UnNerfRoomBalls
.roomBall
	ld a, [hli]
	cp -1
	jr z, .gate
	cp c
	jr nz, .nextRoomBall
	ld de, wToggleableObjectList
.findEnd
	ld a, [de]
	cp -1
	jr z, .append
	inc de
	inc de
	jr .findEnd
.append
	ld a, [hli]
	ld [de], a
	inc de
	ld a, [hld]
	ld [de], a
	inc de
	ld a, -1
	ld [de], a
.nextRoomBall
	inc hl
	inc hl
	jr .roomBall
.gate
	ld a, [wNumHoFTeams]
	and a
	jr nz, .champion
	ld hl, wToggleableObjectFlags + UNNERF_TOGGLE_LANCE_BALL / 8
	set UNNERF_TOGGLE_LANCE_BALL % 8, [hl]
	ld hl, wToggleableObjectFlags + UNNERF_TOGGLE_CABIN_BALL / 8
	set UNNERF_TOGGLE_CABIN_BALL % 8, [hl]
	ret
.champion
	ld a, [wStatusFlags4]
	bit BIT_BATTLE_OVER_OR_BLACKOUT, a
	ret nz
	ld hl, UnNerfRegenToggles
	ld de, wToggleableObjectFlags
	call .apply
	ld hl, UnNerfRegenEvents
	ld de, wEventFlags
	call .apply
	ld hl, UnNerfRegenHidden
	ld de, wObtainedHiddenItemsFlags
	call .apply
	ld hl, UnNerfRegenMons
	call .mons
	ld a, c
	cp SILPH_CO_7F
	jr nz, .notSilph7F
	ld hl, wStatusFlags4
	res BIT_GOT_LAPRAS, [hl]
.notSilph7F
	ld a, c
	cp ROUTE_22
	ret nz
	ld hl, wToggleableObjectFlags + TOGGLE_ROUTE_22_RIVAL_2 / 8
	set TOGGLE_ROUTE_22_RIVAL_2 % 8, [hl]
	ret
.apply
	ld a, [hli]
	cp -1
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
	jr .apply
.skip
	inc hl
	inc hl
	jr .apply
.mons
	ld a, [hli]
	cp -1
	ret z
	cp c
	jr nz, .monSkip6
	ld a, [wYCoord]
	cp [hl]
	inc hl
	jr nz, .monApply
	ld a, [wXCoord]
	cp [hl]
	jr z, .monSkip5
.monApply
	inc hl
	ld a, [hli]
	ld e, a
	ld d, 0
	call .monFlag
	ld a, [hli]
	ld e, a
	ld a, [hli]
	ld d, a
	push hl
	ld hl, wEventFlags
	add hl, de
	ld d, h
	ld e, l
	pop hl
	ld a, [de]
	and [hl]
	ld [de], a
	inc hl
	jr .mons
.monSkip6
	inc hl
.monSkip5
	ld de, 6
	add hl, de
	jr .mons
.monFlag
	push hl
	ld hl, wToggleableObjectFlags
	add hl, de
	ld d, h
	ld e, l
	pop hl
	ld a, [de]
	and [hl]
	ld [de], a
	inc hl
	ret

INCLUDE "data/maps/unnerf_regen.asm"
