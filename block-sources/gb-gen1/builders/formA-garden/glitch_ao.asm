UnNerfGardenGlitchMons:
	db $c0, $6e
	db $c3, $88
	db $c6, $6f
	db $c9, $17
	db $cb, $96
	db $cd, $11
	db $ce, $2d
	db $cf, $72
	db $d1, $6f
	db $d4, $88
	db $d7, $6e
	db $da, $17
	db $dc, $96
	db $de, $11
	db $f3, $55
	db $f6, $65
	db $f7, $97
	db $f8, $a5
	db $fa, $a7
	db $fc, $11
	db $fd, $68
	db $fe, $25
	db $4f, $4f
.end
DEF UNNERF_GARDEN_GLITCH_COUNT EQU (UnNerfGardenGlitchMons.end - UnNerfGardenGlitchMons) / 2
