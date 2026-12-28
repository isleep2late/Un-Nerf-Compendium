UnNerfInitBattleSpecies::
	callfar UnNerfGardenInitSpecies
	ld a, [wEnemyMonSpecies2]
	ret nc
	xor a
	ret
