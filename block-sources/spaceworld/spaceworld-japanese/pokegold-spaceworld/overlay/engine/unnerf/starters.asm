UnNerfStartersStart:

UnNerfGiveStarters::
	callfar GivePoke
	ld hl, .list
.loop
	ld a, [hli]
	and a
	ret z
	ld b, a
	ld a, [wPlayerStarter]
	cp b
	jr z, .loop
	push hl
	ld a, b
	ld [wCurPartySpecies], a
	ld a, 5
	ld [wCurPartyLevel], a
	callfar GivePoke
	ld a, [wPartyCount]
	dec a
	ld hl, wPartyMon1Item
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld [hl], 0
	pop hl
	jr .loop

.list
	db DEX_HONOGUMA, DEX_CRUISE, DEX_HAPPA, 0

UnNerfStartersEnd:
