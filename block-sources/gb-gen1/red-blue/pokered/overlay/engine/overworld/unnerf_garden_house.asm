BillsHouse_Object:
	db $d
	db 4
	db 7, 2, 0, LAST_MAP
	db 7, 3, 0, LAST_MAP
	db 3, 1, 1, BILLS_GARDEN
	db 3, 6, 2, BILLS_GARDEN
	db 0
	db 3
	db SPRITE_MONSTER, 5 + 4, 6 + 4, STAY, NONE, 1
	db SPRITE_SUPER_NERD, 4 + 4, 4 + 4, STAY, NONE, 2
	db SPRITE_SUPER_NERD, 5 + 4, 6 + 4, STAY, NONE, 3
	event_displacement BILLS_HOUSE_WIDTH, 2, 7
	event_displacement BILLS_HOUSE_WIDTH, 3, 7
	event_displacement BILLS_HOUSE_WIDTH, 1, 3
	event_displacement BILLS_HOUSE_WIDTH, 6, 3

UnNerfGardenHouseStub:
	callfar UnNerfGardenHouse
	jr nc, .done
	call EnableAutoTextBoxDrawing
	ld a, $20
	ldh [hTextID], a
	ld hl, UnNerfGardenBillTexts - 2 * ($20 - 1)
	call SetMapTextPointer
	call DisplayTextID
	call RestoreMapTextPointer
.done
	jp EnableAutoTextBoxDrawing

UnNerfGardenBillTexts:
	dw UnNerfGardenBillText

UnNerfGardenBillText:
IF UNNERF_GARDEN_FAR_TEXT
	text_far _UnNerfGardenBillText
	text_end
ELSE
	text_asm
	callfar UnNerfGardenBillPrint
	jp TextScriptEnd
ENDC
