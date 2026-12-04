UnNerfAddMonMoves:
	push de
	predef WriteMonMoves
	pop de
	callfar UnNerfAddMonBay
	ret c
	ld hl, MON_DVS + 1 - MON_MOVES
	add hl, de
	ld c, [hl]
	unnerf_special_move
