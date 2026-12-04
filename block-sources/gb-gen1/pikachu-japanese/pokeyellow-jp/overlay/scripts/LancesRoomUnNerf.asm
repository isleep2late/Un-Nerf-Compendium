UnNerfWalkToLance:
	ld a, [wNumHoFTeams]
	and a
	ret nz
	ld a, PAD_BUTTONS | PAD_CTRL_PAD
	ld [wJoyIgnore], a
	jp WalkToLance.resume
