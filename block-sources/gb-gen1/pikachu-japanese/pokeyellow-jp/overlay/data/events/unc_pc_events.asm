UncEvTable:
	db 0, 5, 1, HIGH(0), LOW(0)
	db 0, HIGH($a1c5), LOW($a1c5), 0
	db POUND, NO_MOVE, NO_MOVE, NO_MOVE
	db 35, 0, 0, 0
	dw UncEvOT0
	db 0, 5, 1, HIGH(0), LOW(0)
	db 0, HIGH($a1c5), LOW($a1c5), 0
	db POUND, NO_MOVE, NO_MOVE, NO_MOVE
	db 35, 0, 0, 0
	dw UncEvOT1
	db MEW, 5, 1, HIGH(0), LOW(0)
	db 0, HIGH($a1c5), LOW($a1c5), 0
	db POUND, NO_MOVE, NO_MOVE, NO_MOVE
	db 35, 0, 0, 0
	dw UncEvOT2
	db BULBASAUR, 5, 0, HIGH(1999), LOW(1999)
	db 1, HIGH($0000), LOW($0000), 168
	db TACKLE, GROWL, NO_MOVE, NO_MOVE
	db 35, 40, 0, 0
	dw UncEvOT3
	db CHARMANDER, 5, 0, HIGH(1999), LOW(1999)
	db 1, HIGH($0000), LOW($0000), 168
	db SCRATCH, GROWL, NO_MOVE, NO_MOVE
	db 35, 40, 0, 0
	dw UncEvOT4
	db EEVEE, 25, 0, HIGH(1999), LOW(1999)
	db 1, HIGH($0000), LOW($0000), 168
	db TACKLE, TAIL_WHIP, NO_MOVE, NO_MOVE
	db 35, 30, 0, 0
	dw UncEvOT5
	db HITMONCHAN, 20, 0, HIGH(1999), LOW(1999)
	db 1, HIGH($0000), LOW($0000), 168
	db COMET_PUNCH, AGILITY, NO_MOVE, NO_MOVE
	db 15, 30, 0, 0
	dw UncEvOT6
	db HITMONLEE, 20, 0, HIGH(1999), LOW(1999)
	db 1, HIGH($0000), LOW($0000), 168
	db DOUBLE_KICK, MEDITATE, NO_MOVE, NO_MOVE
	db 30, 40, 0, 0
	dw UncEvOT7
	db KABUTO, 20, 0, HIGH(1999), LOW(1999)
	db 1, HIGH($0000), LOW($0000), 168
	db SCRATCH, HARDEN, NO_MOVE, NO_MOVE
	db 35, 30, 0, 0
	dw UncEvOT8
	db OMANYTE, 20, 0, HIGH(1999), LOW(1999)
	db 1, HIGH($0000), LOW($0000), 168
	db WATER_GUN, WITHDRAW, NO_MOVE, NO_MOVE
	db 25, 40, 0, 0
	dw UncEvOT9
	db PSYDUCK, 15, 0, HIGH(1999), LOW(1999)
	db 1, HIGH($0000), LOW($0000), 168
	db SCRATCH, AMNESIA, NO_MOVE, NO_MOVE
	db 35, 20, 0, 0
	dw UncEvOT10
	db SQUIRTLE, 5, 0, HIGH(1999), LOW(1999)
	db 1, HIGH($0000), LOW($0000), 168
	db TACKLE, TAIL_WHIP, NO_MOVE, NO_MOVE
	db 35, 30, 0, 0
	dw UncEvOT11
UncEvTableEnd:
DEF UNC_EV_COUNT EQU 12

UncEvOT0:
	db "マリオ@", "@", "@"
UncEvOT1:
	db "フクオカ@", "@"
UncEvOT2:
	db "マクハリ@", "@"
UncEvOT3:
	db "スタジアム@"
UncEvOT4:
	db "スタジアム@"
UncEvOT5:
	db "スタジアム@"
UncEvOT6:
	db "スタジアム@"
UncEvOT7:
	db "スタジアム@"
UncEvOT8:
	db "スタジアム@"
UncEvOT9:
	db "スタジアム@"
UncEvOT10:
	db "スタジアム@"
UncEvOT11:
	db "スタジアム@"
