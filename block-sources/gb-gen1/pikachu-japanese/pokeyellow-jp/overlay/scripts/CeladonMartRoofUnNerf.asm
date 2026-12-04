UnNerfRoofRefund:
	ld a, [wNumHoFTeams]
	and a
	jr z, .print
	push hl
	ldh a, [hItemToRemoveID]
	ld b, a
	ld c, 1
	call GiveItem
	pop hl
.print
	jp PrintText
