UnNerfAddMonMoves:
	push de
	predef WriteMonMoves
	pop de
	push de
	callfar UnNerfSideGrassCatchMoves
	pop de
	ret c
	ld hl, (wPartyMon1DVs + 1) - wPartyMon1Moves
	add hl, de
	ld c, [hl]
	unnerf_special_move
