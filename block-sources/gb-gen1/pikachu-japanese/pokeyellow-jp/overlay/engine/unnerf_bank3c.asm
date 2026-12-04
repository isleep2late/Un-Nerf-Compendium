UnNerfBillsHouseHiddenEvents:
	hidden_event  1,  4, BillsHousePC, SPRITE_FACING_UP
	hidden_event  1,  2, UnNerfBillsCapsule, SPRITE_FACING_UP
	hidden_event  6,  2, UnNerfBillsCapsule, SPRITE_FACING_UP
	db -1

UnNerfBillsCapsule::
	CheckEvent EVENT_LEFT_BILLS_HOUSE_AFTER_HELPING
	jr z, .none
	ld a, [wNumHoFTeams]
	and a
	jr z, .none
	call UnNerfPartyKnowsFly
	jr c, .offer
.none
	predef GetTileAndCoordsInFrontOfPlayer
	ld a, $ff
	ldh [hItemAlreadyFound], a
	ret

.offer
	call EnableAutoTextBoxDrawing
	ld hl, UnNerfBillsPCTextPointer - 2 * (UNNERF_BILLS_PC_TEXT_ID - 1)
	call SetMapTextPointer
	ld hl, wTextPredefFlag
	set BIT_TEXT_PREDEF, [hl]
	ld a, UNNERF_BILLS_PC_TEXT_ID
	ldh [hTextID], a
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
	ld a, UNNERF_GLITCH_CITY_WARP
	ld [wDestinationWarpID], a
	ld hl, wStatusFlags3
	set BIT_WARP_FROM_CUR_SCRIPT, [hl]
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
	jr z, .found
	dec b
	jr nz, .move
	pop hl
	ld de, PARTYMON_STRUCT_LENGTH
	add hl, de
	dec c
	jr nz, .mon
	and a
	ret
.found
	pop hl
	scf
	ret

UnNerfBillsPCTextPointer:
	dw UnNerfBillsPCText

UnNerfBillsPCText:
	text_asm
	ld b, BANK(BillsHouseMonitorText)
	ld hl, BillsHouseMonitorText
	call FarPrintText
	call YesNoChoice
	jp TextScriptEnd

UnNerfDexSkip:
	ld a, [wPokedexNum]
	and a
	ret nz
	ld a, [wNumHoFTeams]
	and a
	jr z, .keep
	xor a
	ret
.keep
	inc a
	ret

UnNerfDexSeen::
	call UnNerfDexSkip
	ret z
	push de
	ld hl, wPokedexSeen
	call UnNerfDexSet
	pop de
	ret

UnNerfDexCatch::
	call UnNerfDexSkip
	jr nz, .native
	inc a
	ret
.native
	push de
	ld a, [wPokedexNum]
	dec a
	ld c, a
	ld b, FLAG_TEST
	ld hl, wPokedexOwned
	predef FlagActionPredef
	ld a, c
	push af
	ld hl, wPokedexOwned
	call UnNerfDexSet
	pop af
	pop de
	and a
	ret

UnNerfDexAddParty::
	call UnNerfDexSkip
	ret z
	push de
	ld a, [wPokedexNum]
	dec a
	ld c, a
	ld b, FLAG_TEST
	ld hl, wPokedexOwned
	predef FlagActionPredef
	ld a, c
	ld [wUnusedAlreadyOwnedFlag], a
	jr UnNerfDexOwnedSeen

UnNerfDexAddEnemy::
	call UnNerfDexSkip
	ret z
	push de
UnNerfDexOwnedSeen:
	ld hl, wPokedexOwned
	call UnNerfDexSet
	ld hl, wPokedexSeen
	call UnNerfDexSet
	pop de
	ret

UnNerfDexSet:
	ld a, [wPokedexNum]
	dec a
	ld c, a
	ld b, FLAG_SET
	predef_jump FlagActionPredef
