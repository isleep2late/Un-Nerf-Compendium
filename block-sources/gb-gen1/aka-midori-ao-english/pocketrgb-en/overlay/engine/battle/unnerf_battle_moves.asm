UnNerfBattleMoves:
	predef WriteMonMoves
	ld a, [wIsInBattle]
	cp 2
	ret nc
	cp 1
	jr nz, .newYork
	callfar UnNerfGardenBattle
	ret c
.newYork
	ld de, wEnemyMonMoves
	ld a, [wEnemyMonDVs + 1]
	ld c, a
	unnerf_special_move

UnNerfInitBattleSpecies:
	callfar UnNerfGardenInitSpecies
	ld a, [wEnemyMonSpecies2]
	ret nc
	xor a
	ret
