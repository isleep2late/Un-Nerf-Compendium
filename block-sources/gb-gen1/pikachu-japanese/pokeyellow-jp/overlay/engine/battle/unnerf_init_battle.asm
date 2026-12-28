UnNerfInitBattleSpecies:
	ld hl, UnNerfGardenInitSpecies
	ld b, BANK(UnNerfGardenInitSpecies)
	call Bankswitch
	ld a, [wEnemyMonSpecies2]
	ret nc
	xor a
	ret
