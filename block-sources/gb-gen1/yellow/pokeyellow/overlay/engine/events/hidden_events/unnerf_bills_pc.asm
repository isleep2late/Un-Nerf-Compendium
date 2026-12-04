UnNerfBillsCapsule::
	CheckEvent EVENT_LEFT_BILLS_HOUSE_AFTER_HELPING
	ret z
	ld a, [wNumHoFTeams]
	and a
	ret z
	ld a, [wPartyCount]
	and a
	ret z
	ld b, a
	ld hl, wPartyMon1Moves
.mon
	push hl
	ld c, NUM_MOVES
.move
	ld a, [hli]
	cp FLY
	jr z, .fly
	dec c
	jr nz, .move
	pop hl
	ld de, PARTYMON_STRUCT_LENGTH
	add hl, de
	dec b
	jr nz, .mon
	ret
.fly
	pop hl
	call EnableAutoTextBoxDrawing
	ld hl, wStatusFlags3
	res BIT_WARP_FROM_CUR_SCRIPT, [hl]
	tx_pre_id BillsHouseMonitorText
	ldh [hTextID], a
	ld hl, UnNerfBillsPCTexts - (BillsHouseMonitorText_id - TextPredefs)
	call SetMapTextPointer
	ld hl, wTextPredefFlag
	set BIT_TEXT_PREDEF, [hl]
	call DisplayTextID
	call RestoreMapTextPointer
	ld a, [wStatusFlags3]
	bit BIT_WARP_FROM_CUR_SCRIPT, a
	ret z
	call BillsHousePC.doCellSeparator
	ld a, ROUTE_14
	ld [wLastMap], a
	ld a, LAST_MAP
	ldh [hWarpDestinationMap], a
	ld a, 4
	ld [wDestinationWarpID], a
	ld hl, wStatusFlags3
	set BIT_WARP_FROM_CUR_SCRIPT, [hl]
	ret

UnNerfBillsPCTexts:
	dw UnNerfBillsPCText

UnNerfBillsPCText:
	text_asm
	ld hl, BillsHouseMonitorText
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .done
	ld hl, wStatusFlags3
	set BIT_WARP_FROM_CUR_SCRIPT, [hl]
.done
	call DisableWaitingAfterTextDisplay
	jp TextScriptEnd
