SECTION "UNC PC Events", ROMX[$4000], BANK[$79]

DEF UNC_PCEV_COUNT EQU 134
DEF UNC_PCEV_SIZE EQU 9

UNCPCEventScript::
	faceplayer
	opentext
	callasm UNCPCEvent_Give
	ifequal 1, .full
	ifequal 2, .mon
	ifequal 3, .egg
	ifequal 4, .visited
	writetext UNCPCEventNoneText
	waitbutton
	closetext
	end

.visited
	writetext UNCPCEventVisitedText
	waitbutton
	closetext
	end

.full
	writetext UNCPCEventFullText
	waitbutton
	closetext
	end

.mon
	writetext UNCPCEventHelloText
	promptbutton
	writetext UNCPCEventGotMonText
	playsound SFX_CAUGHT_MON
	waitsfx
	promptbutton
	writetext UNCPCEventByeText
	waitbutton
	closetext
	end

.egg
	writetext UNCPCEventHelloText
	promptbutton
	writetext UNCPCEventGotEggText
	playsound SFX_GET_EGG
	waitsfx
	promptbutton
	writetext UNCPCEventByeText
	waitbutton
	closetext
	end

UNCPCEventNewMapScript::
	callasm UNCPCEvent_NewVisit
	endcallback

UNCPCEventResetScript::
	callasm UNCPCEvent_NewVisit
	end

UNCPCEvent_NewVisit:
	xor a
	ld [wUNCPCEventVisitDone], a
	ret

UNCPCEvent_BitPtr:
	ld c, a
	srl a
	srl a
	srl a
	ld e, a
	ld d, 0
	ld hl, wUNCPCEventGiven
	add hl, de
	ld a, c
	and 7
	inc a
	ld b, a
	ld a, $80
.shift
	rlca
	dec b
	jr nz, .shift
	ret

UNCPCEvent_IsGiven:
	call UNCPCEvent_BitPtr
	and [hl]
	ret

UNCPCEvent_Give:
	ld a, [wUNCPCEventVisitDone]
	and a
	jr z, .fresh
	ld a, 4
	ld [wScriptVar], a
	ret

.fresh
	ld c, 0
	ld a, 0
.count
	push af
	push bc
	call UNCPCEvent_IsGiven
	pop bc
	jr nz, .counted
	inc c
.counted
	pop af
	inc a
	cp UNC_PCEV_COUNT
	jr c, .count
	ld a, c
	and a
	jr nz, .some
	ld [wScriptVar], a
	ret

.some
	ld a, [wPartyCount]
	cp PARTY_LENGTH
	jr c, .room
	ld a, 1
	ld [wScriptVar], a
	ret

.room
	ld b, c
	call Random
.mod
	cp b
	jr c, .picked
	sub b
	jr .mod

.picked
	ld c, a
	ld a, 0
.find
	push af
	push bc
	call UNCPCEvent_IsGiven
	pop bc
	jr nz, .skip
	ld a, c
	and a
	jr z, .found
	dec c
.skip
	pop af
	inc a
	jr .find

.found
	pop af
	ld [wUNCPCEventIndex], a
	ld l, a
	ld h, 0
	ld d, h
	ld e, l
	add hl, hl
	add hl, hl
	add hl, hl
	add hl, de
	ld de, UNCPCEventTable
	add hl, de
	ld de, wUNCPCEventEntry
	ld bc, UNC_PCEV_SIZE
	call CopyBytes

	xor a
	ld [wMonType], a
	ld a, [wUNCPCEventEntry]
	ld [wCurPartySpecies], a
	ld a, [wUNCPCEventEntry + 1]
	ld [wCurPartyLevel], a
	ld a, [wUNCPCEventEntry + 2]
	bit 0, a
	jr z, .notegg
	predef GiveEgg
	jr .added

.notegg
	predef TryAddMonToParty

.added
	ld a, [wPartyCount]
	dec a
	ld hl, wPartyMonOTs
	call SkipNames
	ld d, h
	ld e, l
	ld hl, UNCPCEventOT
	ld bc, NAME_LENGTH
	call CopyBytes

	ld a, [wPartyCount]
	dec a
	ld hl, wPartyMon1
	call GetPartyLocation
	push hl

	ld bc, MON_MOVES
	add hl, bc
	ld d, h
	ld e, l
	ld hl, wUNCPCEventEntry + 5
	ld bc, NUM_MOVES
	call CopyBytes

	pop hl
	push hl
	ld bc, MON_OT_ID
	add hl, bc
	call Random
	ld [hli], a
	call Random
	ld [hl], a

	pop hl
	push hl
	ld a, [wUNCPCEventEntry + 2]
	bit 1, a
	jr z, .dvs_done
	ld bc, MON_DVS
	add hl, bc
	ld a, $aa
	ld [hli], a
	ld [hl], a
.dvs_done

	pop hl
	push hl
	ld bc, MON_PP
	add hl, bc
	ld d, h
	ld e, l
	pop hl
	push hl
	ld bc, MON_MOVES
	add hl, bc
	predef FillPP

	pop hl
	push hl
	ld bc, MON_HAPPINESS
	add hl, bc
	ld a, [wUNCPCEventEntry + 2]
	bit 0, a
	jr z, .caught
	ld a, [wUNCPCEventEntry + 3]
	ld [hli], a
	xor a
	ld [hli], a
	ld [hli], a
	ld [hl], a
	pop hl
	ld a, 3
	jr .finish

.caught
	inc hl
	inc hl
	ld a, [wUNCPCEventEntry + 3]
	ld [hli], a
	ld a, [wUNCPCEventEntry + 4]
	ld [hl], a

	pop hl
	push hl
	ld a, [wCurPartySpecies]
	ld [wCurSpecies], a
	call GetBaseData
	pop hl
	push hl
	ld bc, MON_MAXHP
	add hl, bc
	ld d, h
	ld e, l
	pop hl
	push hl
	ld bc, MON_STAT_EXP - 1
	add hl, bc
	ld b, FALSE
	predef CalcMonStats
	pop hl
	ld bc, MON_MAXHP
	add hl, bc
	ld a, [hli]
	ld b, a
	ld a, [hl]
	ld c, a
	ld de, MON_HP - MON_MAXHP - 1
	add hl, de
	ld a, b
	ld [hli], a
	ld [hl], c
	ld a, 2

.finish
	push af
	ld a, 1
	ld [wUNCPCEventVisitDone], a
	ld a, [wUNCPCEventIndex]
	call UNCPCEvent_BitPtr
	or [hl]
	ld [hl], a
	ld a, [wCurPartySpecies]
	ld [wNamedObjectIndex], a
	call GetPokemonName
	ld hl, wStringBuffer1
	ld de, wStringBuffer3
	ld bc, MON_NAME_LENGTH
	call CopyBytes
	pop af
	ld [wScriptVar], a
	ret

UNCPCEventOT:
	db "PCNYa@@@@@@"

UNCPCEventHelloText:
	text "Special delivery!"
	line "A gift from the"
	cont "#MON CENTER"
	cont "in NEW YORK!"
	done

UNCPCEventGotMonText:
	text "<PLAYER> received"
	line "@"
	text_ram wStringBuffer3
	text "!"
	done

UNCPCEventGotEggText:
	text "<PLAYER> received"
	line "an EGG of"
	cont "@"
	text_ram wStringBuffer3
	text "!"
	done

UNCPCEventByeText:
	text "I'll have another"
	line "one next time!"
	done

UNCPCEventFullText:
	text "I have a gift from"
	line "the #MON CENTER"
	cont "in NEW YORK, but"
	cont "your party is"
	cont "full. Come back!"
	done

UNCPCEventVisitedText:
	text "That's all I have"
	line "for this visit."
	cont "Come again!"
	done

UNCPCEventNoneText:
	text "You have every"
	line "gift I carry!"
	cont "Thanks a lot!"
	done

UNCPCEventTable:
	db 251, 5, 0, 5, 127, 73, 93, 215, 105
	db 244, 40, 2, 5, 127, 43, 52, 46, 83
	db 243, 40, 2, 5, 127, 43, 84, 46, 98
	db 245, 40, 2, 5, 127, 43, 55, 46, 16
	db 144, 50, 2, 5, 127, 54, 97, 170, 58
	db 146, 50, 2, 5, 127, 83, 97, 203, 53
	db 145, 50, 2, 5, 127, 86, 97, 197, 65
	db 225, 5, 1, 10, 0, 217, 6, 0, 0
	db 1, 5, 1, 10, 0, 33, 45, 246, 0
	db 4, 5, 1, 10, 0, 10, 45, 242, 0
	db 152, 5, 1, 10, 0, 33, 45, 80, 0
	db 155, 5, 1, 10, 0, 33, 43, 38, 0
	db 7, 5, 1, 10, 0, 33, 39, 192, 0
	db 158, 5, 1, 10, 0, 10, 43, 66, 0
	db 69, 5, 1, 10, 0, 22, 142, 0, 0
	db 69, 5, 1, 10, 0, 22, 186, 0, 0
	db 29, 5, 1, 10, 0, 45, 33, 142, 0
	db 29, 5, 1, 10, 0, 45, 33, 186, 0
	db 32, 5, 1, 10, 0, 43, 33, 142, 0
	db 32, 5, 1, 10, 0, 43, 33, 186, 0
	db 206, 5, 1, 10, 0, 99, 111, 32, 0
	db 183, 5, 1, 10, 0, 33, 111, 56, 0
	db 211, 5, 1, 10, 0, 33, 40, 38, 0
	db 223, 5, 1, 10, 0, 55, 133, 0, 0
	db 209, 5, 1, 10, 0, 33, 184, 39, 142
	db 193, 5, 1, 10, 0, 33, 193, 211, 0
	db 9, 40, 2, 5, 127, 55, 44, 229, 182
	db 6, 40, 2, 5, 127, 99, 184, 53, 17
	db 3, 40, 2, 5, 127, 77, 79, 75, 230
	db 173, 5, 1, 10, 0, 1, 204, 227, 129
	db 239, 5, 1, 10, 0, 98, 43, 228, 0
	db 174, 5, 1, 10, 0, 47, 204, 111, 102
	db 240, 5, 1, 10, 0, 52, 185, 0, 0
	db 172, 5, 1, 10, 0, 84, 204, 47, 0
	db 238, 5, 1, 10, 0, 1, 122, 118, 0
	db 173, 5, 1, 10, 0, 1, 204, 227, 80
	db 174, 5, 1, 10, 0, 47, 204, 111, 80
	db 172, 5, 1, 10, 0, 84, 204, 80, 0
	db 54, 5, 1, 10, 0, 10, 39, 80, 0
	db 238, 5, 1, 10, 0, 1, 122, 80, 0
	db 194, 5, 1, 10, 0, 55, 39, 187, 0
	db 118, 5, 1, 10, 0, 64, 39, 14, 0
	db 116, 5, 1, 10, 0, 145, 114, 0, 0
	db 129, 5, 1, 10, 0, 150, 179, 0, 0
	db 183, 5, 1, 10, 0, 33, 111, 146, 0
	db 60, 5, 1, 10, 0, 145, 74, 0, 0
	db 170, 5, 1, 10, 0, 145, 86, 48, 113
	db 226, 5, 1, 10, 0, 33, 145, 16, 0
	db 54, 5, 1, 10, 0, 10, 39, 161, 0
	db 223, 5, 1, 10, 0, 55, 54, 0, 0
	db 72, 5, 1, 10, 0, 40, 109, 0, 0
	db 113, 5, 1, 10, 0, 1, 230, 0, 0
	db 147, 5, 1, 10, 0, 35, 43, 56, 0
	db 115, 5, 1, 10, 0, 4, 185, 0, 0
	db 29, 5, 1, 10, 0, 45, 33, 236, 0
	db 32, 5, 1, 10, 0, 43, 33, 234, 0
	db 128, 5, 1, 10, 0, 33, 39, 98, 0
	db 84, 5, 1, 10, 0, 64, 45, 67, 0
	db 83, 5, 1, 10, 0, 64, 210, 0, 0
	db 198, 5, 1, 10, 0, 64, 251, 0, 0
	db 177, 5, 1, 10, 0, 64, 43, 219, 0
	db 227, 5, 1, 10, 0, 43, 64, 210, 0
	db 21, 5, 1, 10, 0, 64, 45, 49, 0
	db 150, 70, 2, 5, 127, 244, 248, 54, 94
	db 239, 5, 1, 10, 0, 98, 43, 146, 0
	db 81, 5, 1, 10, 0, 33, 97, 0, 0
	db 172, 5, 1, 10, 0, 84, 204, 146, 0
	db 100, 5, 1, 10, 0, 33, 97, 0, 0
	db 173, 5, 1, 10, 0, 1, 204, 227, 184
	db 174, 5, 1, 10, 0, 47, 204, 111, 184
	db 183, 5, 1, 10, 0, 33, 111, 184, 0
	db 172, 5, 1, 10, 0, 84, 204, 184, 0
	db 194, 5, 1, 10, 0, 55, 39, 184, 0
	db 246, 5, 1, 10, 0, 44, 43, 99, 0
	db 200, 5, 1, 10, 0, 45, 149, 95, 0
	db 77, 5, 1, 10, 0, 33, 45, 67, 0
	db 114, 5, 1, 10, 0, 132, 79, 235, 0
	db 98, 5, 1, 10, 0, 145, 43, 232, 0
	db 131, 5, 1, 10, 0, 55, 45, 47, 248
	db 95, 5, 1, 10, 0, 33, 103, 159, 0
	db 120, 5, 1, 10, 0, 33, 106, 239, 0
	db 250, 40, 2, 5, 127, 221, 219, 16, 105
	db 249, 40, 2, 5, 127, 177, 219, 16, 105
	db 151, 5, 2, 5, 127, 1, 0, 0, 0
	db 63, 5, 1, 10, 0, 100, 193, 0, 0
	db 96, 5, 1, 10, 0, 1, 95, 133, 0
	db 102, 5, 1, 10, 0, 140, 95, 230, 0
	db 122, 5, 1, 10, 0, 112, 170, 0, 0
	db 160, 40, 2, 5, 127, 55, 44, 184, 163
	db 154, 40, 2, 5, 127, 115, 77, 235, 34
	db 157, 40, 2, 5, 127, 108, 52, 98, 172
	db 104, 5, 1, 10, 0, 45, 39, 31, 0
	db 74, 5, 1, 10, 0, 33, 229, 0, 0
	db 66, 5, 1, 10, 0, 67, 43, 37, 0
	db 41, 5, 1, 10, 0, 141, 175, 0, 0
	db 225, 5, 1, 10, 0, 217, 191, 0, 0
	db 86, 5, 1, 10, 0, 29, 45, 175, 0
	db 220, 5, 1, 10, 0, 33, 18, 0, 0
	db 163, 5, 1, 10, 0, 33, 45, 101, 0
	db 215, 5, 1, 10, 0, 10, 43, 236, 0
	db 187, 5, 1, 10, 0, 150, 235, 39, 97
	db 43, 5, 1, 10, 0, 71, 73, 0, 0
	db 46, 5, 1, 10, 0, 10, 235, 0, 0
	db 191, 5, 1, 10, 0, 71, 74, 150, 0
	db 190, 5, 1, 10, 0, 10, 39, 102, 0
	db 108, 5, 1, 10, 0, 122, 3, 0, 0
	db 241, 5, 1, 10, 0, 33, 45, 25, 0
	db 161, 5, 1, 10, 0, 33, 111, 146, 0
	db 143, 5, 1, 10, 0, 33, 150, 0, 0
	db 234, 5, 1, 10, 0, 33, 219, 0, 0
	db 66, 5, 1, 10, 0, 67, 43, 206, 0
	db 129, 5, 1, 10, 0, 150, 145, 0, 0
	db 236, 5, 1, 10, 0, 33, 99, 0, 0
	db 206, 5, 1, 10, 0, 99, 111, 31, 0
	db 231, 5, 1, 10, 0, 33, 45, 71, 0
	db 216, 5, 1, 10, 0, 10, 43, 230, 0
	db 202, 5, 1, 10, 0, 243, 219, 194, 102
	db 60, 5, 1, 10, 0, 145, 186, 0, 0
	db 60, 5, 1, 10, 0, 145, 142, 0, 0
	db 143, 5, 1, 10, 0, 33, 186, 0, 0
	db 143, 5, 1, 10, 0, 33, 142, 0, 0
	db 142, 5, 1, 10, 0, 17, 88, 0, 0
	db 133, 5, 1, 10, 0, 33, 39, 74, 0
	db 140, 5, 1, 10, 0, 10, 106, 88, 0
	db 138, 5, 1, 10, 0, 132, 110, 88, 0
	db 137, 5, 1, 10, 0, 33, 160, 176, 112
	db 185, 5, 1, 10, 0, 88, 102, 164, 0
	db 214, 5, 1, 10, 0, 33, 43, 69, 0
	db 165, 5, 1, 10, 0, 33, 112, 0, 0
	db 204, 5, 1, 10, 0, 33, 182, 164, 0
	db 127, 5, 1, 10, 0, 11, 88, 0, 0
	db 123, 5, 1, 10, 0, 98, 43, 49, 0
	db 167, 5, 1, 10, 0, 40, 81, 74, 0
	db 193, 5, 1, 10, 0, 33, 193, 186, 0
