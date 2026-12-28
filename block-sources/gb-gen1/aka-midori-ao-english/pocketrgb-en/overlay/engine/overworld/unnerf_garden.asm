DEF UNNERF_GARDEN_STATE EQUS "(wGameProgressFlagsEnd + 12)"
DEF UNNERF_GARDEN_LAPS EQUS "(wGameProgressFlagsEnd + 13)"
DEF UNNERF_GARDEN_LAST EQUS "(wGameProgressFlagsEnd + 14)"

DEF UNNERF_GARDEN_SWIM EQU 0
DEF UNNERF_GARDEN_OLD_MAN EQU 1
DEF UNNERF_GARDEN_CIRCLE EQU 2
DEF UNNERF_GARDEN_OPEN EQU 3

DEF UNNERF_GARDEN_POND_LAPS EQU 10
DEF UNNERF_GARDEN_BILL_LAPS EQU 3
DEF UNNERF_GARDEN_RATE EQU 25

BillsGarden_h::
	db OVERWORLD
	db BILLS_GARDEN_HEIGHT, BILLS_GARDEN_WIDTH
	dw BillsGarden_Blocks
	dw BillsGarden_TextPointers
	dw BillsGarden_Script
	db 0
	dw BillsGarden_Object

BillsGarden_Object:
	db $2c
	db 4
	db 12, 8, 2, BILLS_HOUSE
	db 12, 9, 2, BILLS_HOUSE
	db 12, 10, 3, BILLS_HOUSE
	db 12, 11, 3, BILLS_HOUSE
	db 0
	db 0
	event_displacement BILLS_GARDEN_WIDTH, 8, 12
	event_displacement BILLS_GARDEN_WIDTH, 9, 12
	event_displacement BILLS_GARDEN_WIDTH, 10, 12
	event_displacement BILLS_GARDEN_WIDTH, 11, 12

BillsGarden_Blocks:
	db $2b, $57, $57, $57, $57, $57, $57, $57, $57, $2a
	db $29, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $28
	db $29, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $28
	db $29, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $0b, $28
	db $29, $0b, $0b, $0b, $31, $31, $0b, $0b, $0b, $28
	db $2c, $3f, $3f, $3b, $31, $31, $3e, $3f, $3f, $2c
	db $57, $57, $57, $25, $38, $39, $24, $57, $57, $57
	db $4d, $77, $77, $56, $3c, $3d, $77, $77, $77, $52
	db $74, $74, $74, $55, $55, $55, $55, $0a, $0a, $4d

BillsGarden_TextPointers:
BillsGarden_Script:
	call EnableAutoTextBoxDrawing
	ld a, [wYCoord]
	cp 12
	ret nz
	ld a, [wXCoord]
	sub 8
	ret c
	cp 4
	ret nc
	ld b, a
	ld a, [wSpritePlayerStateData1FacingDirection]
	and a
	ret nz
	ldh a, [hJoyHeld]
	bit 7, a
	ret z
	ld a, b
	rrca
	and 1
	add 2
	ld c, BILLS_HOUSE
UnNerfGardenWarp:
	ld [wDestinationWarpID], a
	ld a, c
	ldh [hWarpDestinationMap], a
	ld hl, wStatusFlags3
	set BIT_WARP_FROM_CUR_SCRIPT, [hl]
	and a
	ret

UnNerfGardenHouse::
	ld a, [wLastMap]
	cp BILLS_GARDEN
	jr nz, .lastMapDone
	ld a, ROUTE_25
	ld [wLastMap], a
.lastMapDone
	ld a, [wNumHoFTeams]
	and a
	ret z
	ld a, [UNNERF_GARDEN_STATE]
	cp UNNERF_GARDEN_OPEN
	jr z, .open
	cp UNNERF_GARDEN_CIRCLE
	jr z, .circle
	and a
	ret
.open
	ld a, [wYCoord]
	cp 3
	jr nz, .no
	ld a, [wXCoord]
	ld b, 1
	cp 1
	jr z, .capsule
	inc b
	cp 6
	jr nz, .no
.capsule
	ld a, [wSpritePlayerStateData1FacingDirection]
	cp SPRITE_FACING_UP
	jr nz, .no
	ldh a, [hJoyHeld]
	bit 6, a
	jr z, .no
	ld a, b
	ld c, BILLS_GARDEN
	jr UnNerfGardenWarp
.no
	and a
	ret
.circle
	ld a, [wYCoord]
	sub 4
	jr c, .off
	cp 3
	jr nc, .off
	ld b, a
	add a
	add b
	ld b, a
	ld a, [wXCoord]
	sub 5
	jr c, .off
	cp 3
	jr nc, .off
	add b
	ld c, a
	ld b, 0
	ld hl, .ring
	add hl, bc
	ld a, [hl]
	and a
	jr z, .no
	ld bc, 8 << 8 | UNNERF_GARDEN_BILL_LAPS * 8
	call UnNerfGardenLap
	jr nc, .no
	ld a, SFX_SWITCH
	call PlaySoundWaitForCurrent
	call WaitForSoundToFinish
	ld a, UNNERF_GARDEN_OPEN
	call UnNerfGardenNext
	scf
	ret
.off
	xor a
	ld [UNNERF_GARDEN_LAST], a
	ld [UNNERF_GARDEN_LAPS], a
	ret
.ring
	db 1, 2, 3
	db 8, 0, 4
	db 7, 6, 5

UnNerfGardenRoute25::
	ld a, [wNumHoFTeams]
	and a
	ret z
	ld a, [UNNERF_GARDEN_STATE]
	cp UNNERF_GARDEN_SWIM
	ret nz
	ld a, [wWalkBikeSurfState]
	cp 2
	jr z, .surfing
	xor a
	ld [UNNERF_GARDEN_LAST], a
	ret
.surfing
	ld a, [wYCoord]
	sub 8
	ret c
	cp 4
	ret nc
	ld c, 0
	ld a, [wXCoord]
	sub 38
	ret c
	cp 6
	jr c, .pond
	ld c, 8
	sub 10
	ret c
	cp 6
	ret nc
.pond
	cp 2
	jr c, .left
	cp 4
	ret c
	inc c
	ld a, [wYCoord]
	cp 10
	jr c, .got
	inc c
	jr .got
.left
	ld a, [wYCoord]
	cp 10
	jr c, .got
	inc c
	inc c
	inc c
.got
	ld a, [UNNERF_GARDEN_LAST]
	and a
	jr z, .samePond
	dec a
	xor c
	and 8
	jr z, .samePond
	xor a
	ld [UNNERF_GARDEN_LAST], a
	ld [UNNERF_GARDEN_LAPS], a
.samePond
	ld a, c
	inc a
	ld bc, 4 << 8 | UNNERF_GARDEN_POND_LAPS * 4
	call UnNerfGardenLap
	ret nc
	ld a, UNNERF_GARDEN_OLD_MAN
	jr UnNerfGardenNext

UnNerfGardenOldMan::
	ld a, [wNumHoFTeams]
	and a
	ret z
	ld a, [UNNERF_GARDEN_STATE]
	cp UNNERF_GARDEN_OLD_MAN
	ret nz
	ld a, UNNERF_GARDEN_CIRCLE
UnNerfGardenNext:
	ld [UNNERF_GARDEN_STATE], a
	ld a, SFX_GET_ITEM_2
	call PlaySoundWaitForCurrent
	jp WaitForSoundToFinish

UnNerfGardenLap:
	ld d, a
	ld a, [UNNERF_GARDEN_LAST]
	cp d
	jr z, .none
	ld e, a
	ld a, d
	ld [UNNERF_GARDEN_LAST], a
	ld a, e
	and a
	jr z, .none
	ld a, d
	sub e
	dec b
	and b
	ld hl, UNNERF_GARDEN_LAPS
	cp 1
	jr z, .forward
	cp b
	jr z, .back
	ld [hl], 0
	jr .none
.forward
	inc [hl]
	ld a, [hl]
	jr .check
.back
	dec [hl]
	ld a, [hl]
	cpl
	inc a
.check
	cp c
	jr nz, .none
	xor a
	ld [hl], a
	ld [UNNERF_GARDEN_LAST], a
	scf
	ret
.none
	and a
	ret

UnNerfGardenIsHere:
	ld a, [wCurMap]
	cp BILLS_GARDEN
	ret

UnNerfGardenRate::
	call UnNerfGardenIsHere
	jr nz, .native
	hlcoord 9, 9
	ld a, [wGrassTile]
	cp [hl]
	ld l, UNNERF_GARDEN_RATE
	jr z, .rate
	ld l, 0
.rate
	scf
	ret
.native
	ld b, BANK(UnNerfEncounterRate)
	ld hl, UnNerfEncounterRate
	jp Bankswitch

UnNerfGardenWildHook::
	call UnNerfGardenIsHere
	jr z, .garden
	ld b, BANK(UnNerfWildHook)
	ld hl, UnNerfWildHook
	jp Bankswitch
.garden
	call UnNerfGardenRandom
	cp 200
	jr nc, .garden
	cp 100
	jr c, .roll
	sub 100
.roll
	ld hl, UnNerfGardenWildTable
.pick
	sub [hl]
	inc hl
	jr c, .picked
	inc hl
	jr .pick
.picked
	ld b, [hl]
	ld a, b
	and a
	jr nz, .gotSpecies
.glitch
	call UnNerfGardenRandom
	cp 256 / UNNERF_GARDEN_GLITCH_COUNT * UNNERF_GARDEN_GLITCH_COUNT - 1
	jr z, .glitchIn
	jr nc, .glitch
.glitchIn
	ld c, a
.glitchMod
	ld a, c
	sub UNNERF_GARDEN_GLITCH_COUNT
	jr c, .gotGlitch
	ld c, a
	jr .glitchMod
.gotGlitch
	ld b, 0
	ld hl, UnNerfGardenGlitchMons
	add hl, bc
	add hl, bc
	ld b, [hl]
.gotSpecies
	ld a, b
	ld [wCurPartySpecies], a
	ld [wEnemyMonSpecies2], a
.level
	call UnNerfGardenRandom
	and a
	jr z, .level
	ld [wCurEnemyLevel], a
	ld b, a
	ld a, [wRepelRemainingSteps]
	and a
	ret z
	ld a, [wPartyMon1Level]
	ld c, a
	ld a, b
	cp c
	ret

UnNerfGardenRandom:
	call Random
	ldh a, [hRandomSub]
	ld d, a
	ldh a, [hRandomAdd]
	swap a
	xor d
	ret

UnNerfGardenInitSpecies::
	call UnNerfGardenIsHere
	jr z, .garden
	ld b, BANK(UnNerfGlitchWild)
	ld hl, UnNerfGlitchWild
	jp Bankswitch
.garden
	ld a, [wCurOpponent]
	and a
	ret nz
	scf
	ret

UnNerfGardenFind:
	call UnNerfGardenIsHere
	jr nz, .no
	ld a, [wIsInBattle]
	dec a
	jr nz, .no
	ld a, [wEnemyMonSpecies]
	ld b, a
	ld hl, UnNerfGardenGlitchMons
	ld c, UNNERF_GARDEN_GLITCH_COUNT
.loop
	ld a, [hli]
	cp b
	ld a, [hli]
	jr z, .yes
	dec c
	jr nz, .loop
.no
	and a
	ret
.yes
	scf
	ret

UnNerfGardenBattle::
	call UnNerfGardenIsHere
	jr nz, .native
	call UnNerfGardenFind
	jr c, .garden
IF UNNERF_GARDEN_BATTLE_CHAIN
.native
	ld b, BANK(UNNERF_GARDEN_NATIVE_BATTLE)
	ld hl, UNNERF_GARDEN_NATIVE_BATTLE
	jp Bankswitch
ELSE
	ret
.native
	ld b, BANK(UNNERF_GARDEN_NATIVE_BATTLE)
	ld hl, UNNERF_GARDEN_NATIVE_BATTLE
	jp Bankswitch
ENDC
.garden
	ld b, a
	ld a, [wCurPartySpecies]
	push af
	ld a, b
	ld [wCurPartySpecies], a
	ld [wCurSpecies], a
	call GetMonHeader
	ld hl, wMonHMoves
	ld de, wEnemyMonMoves
	ld bc, NUM_MOVES
	call CopyData
	ld de, wEnemyMonMoves
	predef WriteMonMoves
	pop af
	ld [wCurPartySpecies], a
	ld [wCurSpecies], a
	call GetMonHeader
	scf
	ret

UnNerfGardenPartyStatExp::
	call UnNerfGardenFind
	jr c, .garden
	ld b, BANK(UnNerfPartyStatExp)
	ld hl, UnNerfPartyStatExp
	jp Bankswitch
.garden
	push de
	ld hl, -8
	add hl, de
	ld d, h
	ld e, l
	ld hl, wEnemyMonMoves
	ld bc, NUM_MOVES
	call CopyData
	pop de
	call UnNerfGardenFixExp
	xor a
	ld b, NUM_STATS * 2
.loop
	inc de
	ld [de], a
	dec b
	jr nz, .loop
	ret

UnNerfGardenFixExp:
	push de
	ld b, BANK(UnNerfMaxLevelExp)
	ld hl, UnNerfMaxLevelExp
	call Bankswitch
	ld a, d
	pop de
	ld b, a
	ld h, d
	ld l, e
	ld a, [wCurEnemyLevel]
	cp 2
	jr nc, .notOne
	xor a
	ld [hld], a
	ld [hld], a
	ld [hl], a
	ret
.notOne
	cp b
	ret z
	ret c
	ldh a, [hExperience + 2]
	ld [hld], a
	ldh a, [hExperience + 1]
	ld [hld], a
	ldh a, [hExperience]
	ld [hl], a
	ret

UnNerfGardenWildTable::
	db 10, EEVEE
	db 20, JOLTEON
	db 20, VAPOREON
	db 20, FLAREON
	db 30, 0
	db UNNERF_GARDEN_GLITCH_COUNT
INCLUDE "data/maps/unnerf_garden_glitch.asm"

IF UNNERF_GARDEN_FAR_TEXT
_UnNerfGardenBillText::
	text "BILL: Whoa, bud!"
	line "My CELL SEPARATOR"
	cont "started up alone!"

	para "Both pods are"
	line "wide open!"
	done
ELSE
UnNerfGardenBillPrint::
	ld hl, .text
	jp PrintText

.text
	text "マサキ『うわっ　なんや！？"
	line "ぶんり　プログラムが"
	cont "かってに　うごきだしたで！"

	para "カプセルが　ふたつとも"
	line "あきっぱなしや！"
	done
ENDC
