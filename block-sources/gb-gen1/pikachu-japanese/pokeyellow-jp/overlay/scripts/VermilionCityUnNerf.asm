UnNerfSSAnneLeft:
	call UnNerfShipInPort
	jr nc, .native
	xor a
	ret
.native
	CheckEvent EVENT_SS_ANNE_LEFT
	ret

UnNerfShipInPort:
	ld a, [wNumHoFTeams]
	and a
	ret z
	ld b, S_S_TICKET
	predef GetQuantityOfItemInBag
	ld a, b
	cp 1
	ccf
	ret
