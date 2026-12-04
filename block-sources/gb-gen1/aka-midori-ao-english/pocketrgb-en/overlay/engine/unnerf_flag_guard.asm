UnNerfFlagGuard:
	ld a, c
	inc a
	jr nz, .native
	ld a, [wNumHoFTeams]
	and a
	jr z, .native
	ld c, 1
	ret
.native
	push hl
	push de
	push bc
	jp FlagAction.unNerfAfterPush
