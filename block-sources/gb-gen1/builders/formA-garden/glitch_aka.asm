UnNerfGardenGlitchMons:
	db $f8, $a5
	db $9c, $9c
.end
DEF UNNERF_GARDEN_GLITCH_COUNT EQU (UnNerfGardenGlitchMons.end - UnNerfGardenGlitchMons) / 2
