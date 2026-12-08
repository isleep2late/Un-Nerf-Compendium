MansionMonsB1:
	db 10 ; grass encounter rate
IF DEF(_RED)
	db 35, VULPIX
	db 31, KOFFING
	db 35, GROWLITHE
	db 32, PONYTA
	db 31, KOFFING
	db 40, WEEZING
	db 34, PONYTA
	db 35, GRIMER
	db 38, MAGMAR
	db 42, MUK
ENDC
IF DEF(_GREEN)
	db 35, GROWLITHE
	db 31, GRIMER
	db 35, VULPIX
	db 32, PONYTA
	db 31, GRIMER
	db 40, MUK
	db 34, PONYTA
	db 35, KOFFING
	db 38, MAGMAR
	db 42, WEEZING
ENDC
IF DEF(_BLUE)
	db 35, VULPIX
	db 31, GRIMER
	db 35, GROWLITHE
	db 32, PONYTA
	db 31, GRIMER
	db 40, MUK
	db 34, PONYTA
	db 35, KOFFING
	db 38, MAGMAR
	db 42, WEEZING
ENDC
	db 0 ; water encounter rate
