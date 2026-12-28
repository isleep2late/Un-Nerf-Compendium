UnNerfBattleMoves:
	predef WriteMonMoves
	callfar UnNerfGardenBattle
	ret c
	ld a, [wIsInBattle]
	and 2
	ret nz
	ld de, wEnemyMonMoves
	ld a, [wEnemyMonDVs + 1]
	ld c, a
	unnerf_special_move

UnNerfSeenFlag::
	ld a, c
	cp NUM_POKEMON
	jr c, .flag
	ld a, [wNumHoFTeams]
	and a
	ret nz
.flag
	predef_jump FlagActionPredef
