UnNerfDexFlagAction::
	ld a, c
	inc a
	jp nz, FlagAction
	ld a, [wNumHoFTeams]
	and a
	jp z, FlagAction
	ld a, b
	cp FLAG_TEST
	ret nz
	ld c, 1
	ret

UnNerfClampDim::
	ld a, [wNumHoFTeams]
	and a
	ret z
	ld a, e
	call .nibble
	swap a
	call .nibble
	swap a
	ld e, a
	ret
.nibble
	ld d, a
	and $0f
	jr nz, .notZero
	inc a
.notZero
	cp 8
	jr c, .fits
	ld a, 7
.fits
	xor d
	and $0f
	xor d
	ret
