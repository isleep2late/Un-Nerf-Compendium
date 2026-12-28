UnNerfGardenGlitchMons:
	db $cb, MAGNEMITE
	db $e8, SEAKING
	db $e9, NIDORINO
	db $ef, WIGGLYTUFF
	db $f0, CHARIZARD
	db $f5, SNORLAX
	db $1f, $1f
.end
DEF UNNERF_GARDEN_GLITCH_COUNT EQU (UnNerfGardenGlitchMons.end - UnNerfGardenGlitchMons) / 2
