INCLUDE "engine/unnerf_glitch_consts.asm"
INCLUDE "engine/unnerf_missingno_consts.asm"

DEF GLITCH_ROW_SIZE EQU 4
DEF GLITCH_CITY_WARP EQU 4
DEF UNNERF_BILLS_TEXT_ID EQU $20

UnNerfFindGlitch:
	ld b, a
	ld hl, UnNerfGlitchMons
.loop
	ld a, [hl]
	cp $ff
	scf
	ret z
	cp b
	ret z
	inc hl
	inc hl
	inc hl
	inc hl
	jr .loop

UnNerfGlitchOwned:
	push hl
	inc hl
	inc hl
	ld a, [hli]
	ld c, [hl]
	inc c
	dec c
	jr z, .always
	ld hl, wPokedexOwned
	add l
	ld l, a
	jr nc, .noCarry
	inc h
.noCarry
	ld a, [hl]
	and c
	pop hl
	ret
.always
	pop hl
	or 1
	ret

UnNerfGlitchPick:
	ld hl, UnNerfGlitchMons
	ld d, 0
.count
	ld a, [hl]
	cp $ff
	jr z, .counted
	call UnNerfGlitchOwned
	jr z, .notOwned
	inc d
.notOwned
	ld bc, GLITCH_ROW_SIZE
	add hl, bc
	jr .count
.counted
	ld a, d
	and a
	jr z, .none
.roll
	push de
	call Random
	pop de
	and GLITCH_PICK_MASK
	cp d
	jr nc, .roll
	ld e, a
	ld hl, UnNerfGlitchMons
.find
	call UnNerfGlitchOwned
	jr z, .next
	ld a, e
	and a
	jr z, .found
	dec e
.next
	ld bc, GLITCH_ROW_SIZE
	add hl, bc
	jr .find
.found
	ld a, [hl]
	ld [wcf91], a
	ld [wEnemyMonSpecies2], a
	ld a, SIDE_GRASS_LEVEL
	ld [wCurEnemyLVL], a
	and a
	ret
.none
	scf
	ret

UnNerfGlitchMoves:
	push de
	push af
	ld hl, wMonHMoves
	call UnNerfCopyMoves
	pop af
	pop de
	ld c, a
	ld a, [wcf91]
	push af
	ld a, c
	ld [wcf91], a
	predef WriteMonMoves
	pop af
	ld [wcf91], a
	ret

UnNerfGlitchWild::
	ld a, [wCurOpponent]
	and a
	ret nz
	ld a, [wCurEnemyLVL]
	cp SIDE_GRASS_LEVEL
	jr nz, .no
	call UnNerfAreaLookupPos
	ret nc
	ld bc, AREA_KIND
	add hl, bc
	bit LIST_GLITCH_BIT, [hl]
	jr z, .no
	scf
	ret
.no
	and a
	ret

UnNerfPartyKnowsFly:
	ld a, [wPartyCount]
	and a
	ret z
	ld c, a
	ld hl, wPartyMon1Moves
.mon
	ld b, NUM_MOVES
	push hl
.move
	ld a, [hli]
	cp FLY
	jr z, .yes
	dec b
	jr nz, .move
	pop hl
	ld de, wPartyMon2 - wPartyMon1
	add hl, de
	dec c
	jr nz, .mon
	and a
	ret
.yes
	pop hl
	scf
	ret

UnNerfBillsCapsule::
	CheckEvent EVENT_LEFT_BILLS_HOUSE_AFTER_HELPING
	ret z
	ld a, [wNumHoFTeams]
	and a
	ret z
	call UnNerfPartyKnowsFly
	ret nc
	call EnableAutoTextBoxDrawing
	ld a, UNNERF_BILLS_TEXT_ID
	ldh [hSpriteIndexOrTextID], a
	ld hl, UnNerfBillsTextPointers - 2 * (UNNERF_BILLS_TEXT_ID - 1)
	call SetMapTextPointer
	ld hl, wTextPredefFlag
	set 0, [hl]
	call DisplayTextID
	call RestoreMapTextPointer
	ld a, [wCurrentMenuItem]
	and a
	ret nz
	ld hl, BillsHousePC.doCellSeparator
	ld b, BANK(BillsHousePC)
	call Bankswitch
	ld a, ROUTE_14
	ld [wLastMap], a
	ld a, LAST_MAP
	ldh [hWarpDestinationMap], a
	ld a, GLITCH_CITY_WARP
	ld [wDestinationWarpID], a
	ld hl, wd72d
	set 3, [hl]
	ret

UnNerfBillsTextPointers:
	dw UnNerfBillsText

UnNerfBillsText:
	text_asm
	ld hl, UnNerfBillsMonitorText
	call PrintText
	call YesNoChoice
	ld a, 1
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a
	jp TextScriptEnd

UnNerfBillsMonitorText:
	text_far _BillsHouseMonitorText
	text_end

INCLUDE "engine/unnerf_glitch_tables.asm"

UnNerfMissingNoHeaderFix::
	ld a, [wNumHoFTeams]
	and a
	ret z
	ld a, [wd0b5]
	cp MISSINGNO_INDEX
	ret nz
	ld hl, UnNerfMissingNoHeader
	ld de, wMonHeader
	ld c, MISSINGNO_HEADER_SIZE
.copy
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr nz, .copy
	ret

INCLUDE "engine/unnerf_missingno_tables.asm"
