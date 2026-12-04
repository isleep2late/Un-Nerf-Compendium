UnNerfInitBattleSpecies:
	ld hl, UnNerfGlitchWild
	ld b, BANK(UnNerfGlitchWild)
	call Bankswitch
	ld a, [wEnemyMonSpecies2]
	ret nc
	xor a
	ret
