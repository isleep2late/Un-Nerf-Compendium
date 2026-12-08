DEF UNC_EV_FLAGS EQUS "(wGameProgressFlagsEnd + 8)"
DEF UNC_EV_ENTRY_SIZE EQU 19


SECTION "UnNerf PC Events", ROMX

INCLUDE "data/events/unc_pc_events.asm"

UncPCDelivery::
	call UncEvCount
	ld a, c
	and a
	jr nz, .some
	ld hl, UncEvDoneText
	jp PrintText
.some
	ld a, [wPartyCount]
	cp PARTY_LENGTH
	jr c, .room
	ld hl, UncEvFullText
	jp PrintText
.room
	push bc
	ld hl, UncEvHelloText
	call PrintText
	pop bc
	call Random
.mod
	cp c
	jr c, .got
	sub c
	jr .mod
.got
	ld e, a
	ld d, 0
.find
	ld a, d
	call UncEvAvail
	jr nz, .next
	ld a, e
	and a
	jr z, .found
	dec e
.next
	inc d
	jr .find
.found
	push de
	ld a, d
	call UncEvEntry
	push hl
	ld a, [hli]
	ld b, a
	ld a, [hl]
	ld c, a
	call GivePokemon
	pop hl
	jr c, .given
	pop de
	ret
.given
	push hl
	inc hl
	inc hl
	ld bc, wPartyMon1OTID
	call UncEvPartyField
	ld a, [hli]
	and a
	jr z, .fixedID
	inc hl
	inc hl
	call Random
	ld [de], a
	inc de
	call Random
	ld [de], a
	jr .dvs
.fixedID
	ld a, [hli]
	ld [de], a
	inc de
	ld a, [hli]
	ld [de], a
.dvs
	ld bc, wPartyMon1DVs
	call UncEvPartyField
	ld a, [hli]
	and a
	jr z, .fixedDVs
	inc hl
	inc hl
	jr .catch
.fixedDVs
	ld a, [hli]
	ld [de], a
	inc de
	ld a, [hli]
	ld [de], a
.catch
	ld bc, wPartyMon1CatchRate
	call UncEvPartyField
	ld a, [hli]
	and a
	jr z, .moves
	ld [de], a
.moves
	ld bc, wPartyMon1Moves
	call UncEvPartyField
	ld bc, NUM_MOVES
	call CopyData
	ld bc, wPartyMon1PP
	call UncEvPartyField
	ld bc, NUM_MOVES
	call CopyData
	ld a, [hli]
	ld h, [hl]
	ld l, a
	push hl
	ld a, [wPartyCount]
	dec a
	ld hl, wPartyMonOT
	ld bc, NAME_LENGTH
	call AddNTimes
	ld d, h
	ld e, l
	pop hl
	ld bc, NAME_LENGTH
	call CopyData
	pop hl
	ld a, [hli]
	ld [wCurSpecies], a
	ld a, [hl]
	ld [wCurEnemyLevel], a
	call GetMonHeader
	ld bc, wPartyMon1MaxHP
	call UncEvPartyField
	push de
	ld bc, wPartyMon1HPExp - 1
	call UncEvPartyField
	ld h, d
	ld l, e
	pop de
	push de
	ld b, 0
	call CalcStats
	pop hl
	ld bc, wPartyMon1HP
	call UncEvPartyField
	ld a, [hli]
	ld [de], a
	inc de
	ld a, [hl]
	ld [de], a
	pop de
	ld a, d
	call UncEvBit
	ld a, b
	or [hl]
	ld [hl], a
	ret

UncEvPartyField:
	push hl
	ld a, [wPartyCount]
	dec a
	ld h, b
	ld l, c
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld d, h
	ld e, l
	pop hl
	ret

UncEvCount:
	ld c, 0
	ld d, 0
.loop
	ld a, d
	cp UNC_EV_COUNT
	ret nc
	call UncEvAvail
	jr nz, .skip
	inc c
.skip
	inc d
	jr .loop

UncEvAvail:
	push bc
	push hl
	push af
	call UncEvEntry
	ld a, [hl]
	and a
	jr z, .none
	pop af
	call UncEvBit
	pop hl
	pop bc
	ret
.none
	pop af
	pop hl
	pop bc
	or 1
	ret

UncEvEntry:
	ld hl, UncEvTable
	ld bc, UNC_EV_ENTRY_SIZE
	jp AddNTimes

UncEvBit:
	push af
	srl a
	srl a
	srl a
	add LOW(UNC_EV_FLAGS)
	ld l, a
	ld a, HIGH(UNC_EV_FLAGS)
	adc 0
	ld h, a
	pop af
	and 7
	ld b, 1
	jr z, .done
.shift
	sla b
	dec a
	jr nz, .shift
.done
	ld a, b
	and [hl]
	ret

UncEvHelloText:
	text "Hi! I'm a delivery"
	line "man for #MON"
	cont "CENTERS."

	para "I've got a special"
	line "#MON for you!"
	prompt

UncEvFullText:
	text "Hi! I've got a"
	line "#MON for you,"
	cont "but your party is"
	cont "full."

	para "I'll hold onto it"
	line "until you make"
	cont "room!"
	done

UncEvDoneText:
	text "That was every"
	line "delivery I had"
	cont "for you. Thanks!"
	done

