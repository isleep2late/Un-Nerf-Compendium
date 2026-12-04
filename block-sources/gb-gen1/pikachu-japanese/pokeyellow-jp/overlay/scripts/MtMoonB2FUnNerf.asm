MtMoonB2FUnNerfSetScript:
	ld a, [wNumHoFTeams]
	and a
	ld a, SCRIPT_MTMOONB2F_DEFAULT
	jr nz, .set
	CheckBothEventsSet EVENT_GOT_DOME_FOSSIL, EVENT_GOT_HELIX_FOSSIL
	ld a, SCRIPT_MTMOONB2F_MOVE_SUPER_NERD
	jr nz, .set
	ld a, SCRIPT_MTMOONB2F_DEFAULT
.set
	jp MtMoonB2FSetScript
