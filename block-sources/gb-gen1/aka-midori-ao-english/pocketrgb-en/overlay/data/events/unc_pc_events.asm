UncEvTable:
	db MEW, 5, 1, HIGH(0), LOW(0)
	db 0, HIGH($a1c5), LOW($a1c5), 0
	db POUND, NO_MOVE, NO_MOVE, NO_MOVE
	db 35, 0, 0, 0
	dw UncEvOT0
	db MEW, 5, 1, HIGH(0), LOW(0)
	db 0, HIGH($a1c5), LOW($a1c5), 0
	db POUND, NO_MOVE, NO_MOVE, NO_MOVE
	db 35, 0, 0, 0
	dw UncEvOT1
	db MEW, 5, 1, HIGH(0), LOW(0)
	db 0, HIGH($a1c5), LOW($a1c5), 0
	db POUND, NO_MOVE, NO_MOVE, NO_MOVE
	db 35, 0, 0, 0
	dw UncEvOT2
	db MEW, 5, 1, HIGH(0), LOW(0)
	db 0, HIGH($a1c5), LOW($a1c5), 0
	db POUND, NO_MOVE, NO_MOVE, NO_MOVE
	db 35, 0, 0, 0
	dw UncEvOT3
	db MEW, 5, 1, HIGH(0), LOW(0)
	db 0, HIGH($a1c5), LOW($a1c5), 0
	db POUND, NO_MOVE, NO_MOVE, NO_MOVE
	db 35, 0, 0, 0
	dw UncEvOT4
	db MEW, 5, 1, HIGH(0), LOW(0)
	db 0, HIGH($a1c5), LOW($a1c5), 0
	db POUND, NO_MOVE, NO_MOVE, NO_MOVE
	db 35, 0, 0, 0
	dw UncEvOT5
	db MEW, 5, 1, HIGH(0), LOW(0)
	db 0, HIGH($a1c5), LOW($a1c5), 0
	db POUND, NO_MOVE, NO_MOVE, NO_MOVE
	db 35, 0, 0, 0
	dw UncEvOT6
	db MEW, 5, 1, HIGH(0), LOW(0)
	db 0, HIGH($a1c5), LOW($a1c5), 0
	db POUND, NO_MOVE, NO_MOVE, NO_MOVE
	db 35, 0, 0, 0
	dw UncEvOT7
	db MEW, 5, 1, HIGH(0), LOW(0)
	db 0, HIGH($a1c5), LOW($a1c5), 0
	db POUND, NO_MOVE, NO_MOVE, NO_MOVE
	db 35, 0, 0, 0
	dw UncEvOT8
	db MEW, 5, 1, HIGH(0), LOW(0)
	db 0, HIGH($a1c5), LOW($a1c5), 0
	db POUND, NO_MOVE, NO_MOVE, NO_MOVE
	db 35, 0, 0, 0
	dw UncEvOT9
	db MEW, 5, 1, HIGH(0), LOW(0)
	db 0, HIGH($a1c5), LOW($a1c5), 0
	db POUND, NO_MOVE, NO_MOVE, NO_MOVE
	db 35, 0, 0, 0
	dw UncEvOT10
	db MEW, 5, 1, HIGH(0), LOW(0)
	db 0, HIGH($a1c5), LOW($a1c5), 0
	db POUND, NO_MOVE, NO_MOVE, NO_MOVE
	db 35, 0, 0, 0
	dw UncEvOT11
	db MEW, 5, 1, HIGH(0), LOW(0)
	db 0, HIGH($a1c5), LOW($a1c5), 0
	db POUND, NO_MOVE, NO_MOVE, NO_MOVE
	db 35, 0, 0, 0
	dw UncEvOT12
	db BULBASAUR, 5, 0, HIGH(2000), LOW(2000)
	db 1, HIGH($0000), LOW($0000), 168
	db TACKLE, GROWL, NO_MOVE, NO_MOVE
	db 35, 40, 0, 0
	dw UncEvOT13
	db CHARMANDER, 5, 0, HIGH(2000), LOW(2000)
	db 1, HIGH($0000), LOW($0000), 168
	db SCRATCH, GROWL, NO_MOVE, NO_MOVE
	db 35, 40, 0, 0
	dw UncEvOT14
	db EEVEE, 25, 0, HIGH(2000), LOW(2000)
	db 1, HIGH($0000), LOW($0000), 168
	db TACKLE, TAIL_WHIP, NO_MOVE, NO_MOVE
	db 35, 30, 0, 0
	dw UncEvOT15
	db HITMONCHAN, 20, 0, HIGH(2000), LOW(2000)
	db 1, HIGH($0000), LOW($0000), 168
	db COMET_PUNCH, AGILITY, NO_MOVE, NO_MOVE
	db 15, 30, 0, 0
	dw UncEvOT16
	db HITMONLEE, 20, 0, HIGH(2000), LOW(2000)
	db 1, HIGH($0000), LOW($0000), 168
	db DOUBLE_KICK, MEDITATE, NO_MOVE, NO_MOVE
	db 30, 40, 0, 0
	dw UncEvOT17
	db KABUTO, 20, 0, HIGH(2000), LOW(2000)
	db 1, HIGH($0000), LOW($0000), 168
	db SCRATCH, HARDEN, NO_MOVE, NO_MOVE
	db 35, 30, 0, 0
	dw UncEvOT18
	db OMANYTE, 20, 0, HIGH(2000), LOW(2000)
	db 1, HIGH($0000), LOW($0000), 168
	db WATER_GUN, WITHDRAW, NO_MOVE, NO_MOVE
	db 25, 40, 0, 0
	dw UncEvOT19
	db PSYDUCK, 15, 0, HIGH(2000), LOW(2000)
	db 1, HIGH($0000), LOW($0000), 168
	db SCRATCH, AMNESIA, NO_MOVE, NO_MOVE
	db 35, 20, 0, 0
	dw UncEvOT20
	db SQUIRTLE, 5, 0, HIGH(2000), LOW(2000)
	db 1, HIGH($0000), LOW($0000), 168
	db TACKLE, TAIL_WHIP, NO_MOVE, NO_MOVE
	db 35, 30, 0, 0
	dw UncEvOT21
UncEvTableEnd:
DEF UNC_EV_COUNT EQU 22

UncEvOT0:
	db "MARIO@", "@", "@", "@", "@", "@"
UncEvOT1:
	db "NAL@", "@", "@", "@", "@", "@", "@", "@"
UncEvOT2:
	db "YOSHIRA@", "@", "@", "@"
UncEvOT3:
	db "YOSHIBA@", "@", "@", "@"
UncEvOT4:
	db "EUROPE@", "@", "@", "@", "@"
UncEvOT5:
	db "AUSTRIA@", "@", "@", "@"
UncEvOT6:
	db "LINKE@", "@", "@", "@", "@", "@"
UncEvOT7:
	db "LUIGIC@", "@", "@", "@", "@"
UncEvOT8:
	db "UK@", "@", "@", "@", "@", "@", "@", "@", "@"
UncEvOT9:
	db "YOSHIBB@", "@", "@", "@"
UncEvOT10:
	db "EUROPE@", "@", "@", "@", "@"
UncEvOT11:
	db "EUROPE@", "@", "@", "@", "@"
UncEvOT12:
	db "FINLAND@", "@", "@", "@"
UncEvOT13:
	db "STADIUM@", "@", "@", "@"
UncEvOT14:
	db "STADIUM@", "@", "@", "@"
UncEvOT15:
	db "STADIUM@", "@", "@", "@"
UncEvOT16:
	db "STADIUM@", "@", "@", "@"
UncEvOT17:
	db "STADIUM@", "@", "@", "@"
UncEvOT18:
	db "STADIUM@", "@", "@", "@"
UncEvOT19:
	db "STADIUM@", "@", "@", "@"
UncEvOT20:
	db "STADIUM@", "@", "@", "@"
UncEvOT21:
	db "STADIUM@", "@", "@", "@"
