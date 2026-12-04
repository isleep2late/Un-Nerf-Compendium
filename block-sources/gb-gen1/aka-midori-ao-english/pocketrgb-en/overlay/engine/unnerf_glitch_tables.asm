IF DEF(_BLUE)
UnNerfGlitchMons:
	db $f8, $a5, 2, $04
	db $4f, $4f, 0, $00
	db $ff
ELSE
UnNerfGlitchMons:
	db $4f, $4f, 0, $00
	db $ff
ENDC
