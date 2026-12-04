UnNerfLanceTextPointers::
	dw LanceText1
	dw PickUpItemText

UnNerfRoofBagFull::
	ld a, [wNumHoFTeams]
	and a
	jr z, .text
	ldh a, [hItemToRemoveID]
	ld b, a
	ld c, 1
	call GiveItem
.text
	ld hl, CeladonMartRoofText_48526
	jp PrintText
