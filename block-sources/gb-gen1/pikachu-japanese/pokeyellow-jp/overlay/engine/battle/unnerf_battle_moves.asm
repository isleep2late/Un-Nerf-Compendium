UnNerfBattleMoves:
	predef WriteMonMoves
	ld a, [wIsInBattle]
	cp 2
	ret nc
	farjp UnNerfGardenBattle
