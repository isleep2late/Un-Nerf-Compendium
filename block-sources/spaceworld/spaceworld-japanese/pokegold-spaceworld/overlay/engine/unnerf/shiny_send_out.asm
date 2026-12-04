ShinySendOutStart:

SetSendOutAnimParam::
	ld a, [wCurPartySpecies]
	ld b, 1
	cp DEX_SUNNY
	jr z, .done
	cp DEX_PIKACHU
	jr z, .done
	ld b, 2
	cp DEX_HOOTHOOT
	jr z, .done
	ld b, 0
	ld hl, wEnemyMonDVs
	ldh a, [hBattleTurn]
	and a
	jr nz, .check
	ld hl, wBattleMonDVs
.check
	ld a, [hl]
	cp $a0
	jr c, .done
	ld a, [hli]
	and $0f
	cp $0a
	jr c, .done
	ld a, [hl]
	cp $a0
	jr c, .done
	ld a, [hl]
	and $0f
	cp $0a
	jr c, .done
	inc b
.done
	ld a, b
	ld [wBattleAnimParam], a
	ret

ShinySendOutEnd:
