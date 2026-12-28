UnNerfGardenGlitchMons:
IF DEF(_RED)
	db $c0, POLIWHIRL
	db $c3, GENGAR
	db $c6, POLIWRATH
	db $c9, ONIX
	db $cb, PIDGEOTTO
	db $cc, MANKEY
	db $cd, MAGNEMITE
	db $ce, ARBOK
	db $cf, BEEDRILL
	db $d1, POLIWRATH
	db $d4, GENGAR
	db $d7, POLIWHIRL
	db $da, ONIX
	db $dc, PIDGEOTTO
	db $dd, TENTACRUEL
	db $de, MAGNEMITE
	db $e0, DODRIO
	db $eb, DODRIO
	db $f3, RAICHU
	db $f6, WIGGLYTUFF
	db $f7, PIDGEOT
	db $f8, RATTATA
	db $fa, NIDORINO
	db $fb, ONIX
	db $fc, MAGNEMITE
	db $fd, JOLTEON
	db $fe, SLOWPOKE
	db $1f, $1f
ENDC
IF DEF(_BLUE)
	db $c0, POLIWHIRL
	db $c3, GENGAR
	db $c6, POLIWRATH
	db $c9, ONIX
	db $cb, PIDGEOTTO
	db $cc, MANKEY
	db $cd, MAGNEMITE
	db $ce, ARBOK
	db $cf, BEEDRILL
	db $d1, POLIWRATH
	db $d4, GENGAR
	db $d7, POLIWHIRL
	db $da, ONIX
	db $dc, PIDGEOTTO
	db $dd, TENTACRUEL
	db $de, MAGNEMITE
	db $e0, DODRIO
	db $eb, DODRIO
	db $f3, RAICHU
	db $f6, WIGGLYTUFF
	db $f7, PIDGEOT
	db $f8, RATTATA
	db $fa, NIDORINO
	db $fb, ONIX
	db $fc, MAGNEMITE
	db $fd, JOLTEON
	db $fe, SLOWPOKE
	db $1f, $1f
ENDC
.end
DEF UNNERF_GARDEN_GLITCH_COUNT EQU (UnNerfGardenGlitchMons.end - UnNerfGardenGlitchMons) / 2
