UnNerfRoofBagFull:
	ld a, [wNumHoFTeams]
	and a
	jp z, PrintText
	push hl
	ldh a, [hItemToRemoveID]
	ld b, a
	ld c, 1
	call GiveItem
	pop hl
	jp PrintText
