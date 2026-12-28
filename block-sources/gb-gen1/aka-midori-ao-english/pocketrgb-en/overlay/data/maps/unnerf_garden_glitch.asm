UnNerfGardenGlitchMons:
IF DEF(_BLUE)
	db $f8, RATTATA
ENDC
	db $4f, $4f
.end
DEF UNNERF_GARDEN_GLITCH_COUNT EQU (UnNerfGardenGlitchMons.end - UnNerfGardenGlitchMons) / 2
