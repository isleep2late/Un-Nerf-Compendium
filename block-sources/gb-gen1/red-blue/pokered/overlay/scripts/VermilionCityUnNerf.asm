UnNerfSSAnneLeft:
	ld a, [wNumHoFTeams]
	and a
	jr nz, .champion
	CheckEvent EVENT_SS_ANNE_LEFT
	ret
.champion
	xor a
	ret
