UnNerfGardenGlitchMons:
	db $c0, $6e
	db $4f, $4f
.end
DEF UNNERF_GARDEN_GLITCH_COUNT EQU (UnNerfGardenGlitchMons.end - UnNerfGardenGlitchMons) / 2
