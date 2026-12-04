UnNerfInitBattleSpecies::
	callfar UnNerfGlitchWild
	ld a, [wEnemyMonSpecies2]
	ret nc
	xor a
	ret
