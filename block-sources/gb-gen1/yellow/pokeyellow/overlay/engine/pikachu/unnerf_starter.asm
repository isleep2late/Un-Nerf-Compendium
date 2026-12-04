UnNerfIsStarterSpeciesAtHL:
	ld a, [hl]
UnNerfIsStarterSpecies:
	cp $ff
	jr nz, .check
	scf
	ret
.check
	sub STARTER
	and $fe
	ret
