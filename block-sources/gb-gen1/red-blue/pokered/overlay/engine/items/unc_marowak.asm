UncGhostHook:
	call UncIsTowerMarowak
	jr nz, .normal
	or 1
	ret
.normal
	callfar IsGhostBattle
	ret

UncIsTowerMarowak:
	ld a, [wCurMap]
	cp POKEMON_TOWER_6F
	ret nz
	ld a, [wPokemonTower6FCurScript]
	cp 4
	ret nz
	ld a, [wEnemyMonSpecies2]
	cp MAROWAK
	ret

UncDoneHook:
	call UncMarowakFix
	ld a, [wBattleType]
	and a
	ret nz
	ld hl, wNumBagItems
	inc a
	ld [wItemQuantity], a
	jp RemoveItemFromInventory

UncMarowakFix:
	ld a, [wCapturedMonSpecies]
	cp MAROWAK
	ret nz
	call UncIsTowerMarowak
	ret nz
	ld a, [wPartyCount]
	dec a
	ld hl, wPartyMon1
	ld bc, wPartyMon2 - wPartyMon1
	call AddNTimes
	call .match
	jr z, .set
	ld hl, wBoxMon1
	call .match
	ret nz
.set
	ld bc, wPartyMon1Type2 - wPartyMon1
	add hl, bc
	ld [hl], GHOST
	SetEvent EVENT_BEAT_GHOST_MAROWAK
	ret
.match
	ld a, [hl]
	cp MAROWAK
	ret nz
	push hl
	ld bc, wPartyMon1DVs - wPartyMon1
	add hl, bc
	ld a, [wEnemyMonDVs]
	cp [hl]
	jr nz, .no
	inc hl
	ld a, [wEnemyMonDVs + 1]
	cp [hl]
.no
	pop hl
	ret
