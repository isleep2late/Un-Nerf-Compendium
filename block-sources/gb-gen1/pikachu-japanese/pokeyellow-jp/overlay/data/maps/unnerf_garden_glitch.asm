UnNerfGardenGlitchMons:
	db $e9, NIDORINO
	db $ec, PIDGEOTTO
	db $f4, PIDGEOTTO
	db $da, FEAROW
	db $e8, SEAKING
	db $f0, CHARIZARD
	db $f5, SNORLAX
	db UNNERF_MISSINGNO, UNNERF_MISSINGNO
.end
DEF UNNERF_GARDEN_GLITCH_COUNT EQU (UnNerfGardenGlitchMons.end - UnNerfGardenGlitchMons) / 2
