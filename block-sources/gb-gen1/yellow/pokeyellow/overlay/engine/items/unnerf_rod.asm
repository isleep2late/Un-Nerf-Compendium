UnNerfRodResponse:
	push bc
	push af
	callfar UnNerfGlitchSpot
	pop bc
	ld a, b
	jr nc, .keep
	xor a
.keep
	pop bc
	ld [wRodResponse], a
	ret
