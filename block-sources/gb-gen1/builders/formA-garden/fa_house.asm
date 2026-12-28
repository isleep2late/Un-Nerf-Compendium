MACRO fa_site
	ld a, c
	cp LOW(\2 + 1)
	jr nz, .no\@
	ld a, b
	cp HIGH(\2 + 1)
	jr nz, .no\@
	ld a, l
	cp \1
	jp z, \3
.no\@
ENDM

UncGardenDispatch::
	ld hl, sp + 6
	ld a, [hli]
	ld b, [hl]
	ld c, a
	ld hl, sp + 3
	ld l, [hl]
	fa_site $07, SITE_HOUSE, UncGardenFAHouse
	fa_site $14, SITE_ROUTE25, UncGardenFARoute25
	fa_site $06, SITE_OLDMAN, UncGardenFAOldMan
	pop bc
	ld b, OLD_DISPATCH_BANK
	ld hl, OLD_DISPATCH
	jp Bankswitch + 3

UncGardenFARoute25:
	call UnNerfGardenRoute25
	jr UncGardenFAEnd

UncGardenFAOldMan:
	call UnNerfGardenOldMan
	ld hl, OLDMAN_TEXT
	ret

UncGardenFAHouse:
	call UnNerfGardenHouse
	jr nc, UncGardenFAEnd
	call EnableAutoTextBoxDrawing
	ld a, $20
	ldh [hTextID], a
	ld hl, UncGardenFATexts - 2 * ($20 - 1)
	call SetMapTextPointer
	ld hl, wTextPredefFlag
	set 0, [hl]
	call DisplayTextID
	call RestoreMapTextPointer
UncGardenFAEnd:
	call EnableAutoTextBoxDrawing
	ld hl, wCurMap
	ret

UncGardenFATexts:
	dw UncGardenFAText

UncGardenFAText:
	text_asm
	call UnNerfGardenBillPrint
	jp TextScriptEnd

UncGardenLanding::
	ld a, [wCurMap]
	cp BILLS_HOUSE
	jr nz, .native
	ld a, e
	ld hl, .left
	cp 2
	jr z, .copy
	ld hl, .right
	cp 3
	jr z, .copy
.native
	ld b, BANK_UnNerfCabinLanding
	ld hl, UnNerfCabinLanding
	jp Bankswitch
.copy
	push de
	ld de, wCurrentTileBlockMapViewPointer
	ld bc, 4
	call CopyData
	pop de
	scf
	ret
.left
	event_displacement BILLS_HOUSE_WIDTH, 1, 3
.right
	event_displacement BILLS_HOUSE_WIDTH, 6, 3
