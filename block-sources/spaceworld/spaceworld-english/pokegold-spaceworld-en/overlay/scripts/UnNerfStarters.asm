INCLUDE "constants.asm"

SECTION "scripts/UnNerfStarters.asm", ROMX

IF DEF(UNC_STARTERS)
UnNerfGiveStarters::
	callab Function60a0
	xor a
	ld [wPartyMon1 + 1], a
	ld hl, .list
.loop
	ld a, [hl+]
	and a
	ret z
	ld b, a
	ld a, [wd265]
	cp b
	jr z, .loop
	push hl
	ld a, b
	ld [wMonDexIndex], a
	ld a, 5
	ld [wCurPartyLevel], a
	callab Function60a0
	ld a, [wPartyCount]
	dec a
	ld hl, wPartyMon1 + 1
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld [hl], 0
	pop hl
	jr .loop
.list
	db DEX_HONOGUMA, DEX_KURUSU, DEX_HAPPA, 0
ENDC
