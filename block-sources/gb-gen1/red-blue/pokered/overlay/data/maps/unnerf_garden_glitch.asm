UnNerfGardenGlitchMons:
IF DEF(_RED)
	db $cd, MAGNEMITE
	db $ce, ARBOK
	db $f7, PIDGEOT
	db $f8, RATTATA
	db $1f, $1f
ENDC
IF DEF(_BLUE)
	db $cd, MAGNEMITE
	db $ce, ARBOK
	db $f8, RATTATA
	db $1f, $1f
ENDC
.end
DEF UNNERF_GARDEN_GLITCH_COUNT EQU (UnNerfGardenGlitchMons.end - UnNerfGardenGlitchMons) / 2
