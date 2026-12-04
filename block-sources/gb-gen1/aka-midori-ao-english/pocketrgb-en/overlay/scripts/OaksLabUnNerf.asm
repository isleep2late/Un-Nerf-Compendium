UnNerfOakRating:
	ld a, [wNumHoFTeams]
	and a
	jr z, .done
	ld hl, .AskText
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .done
	ld hl, wd72d
	set 6, [hl]
	set 7, [hl]
	ld a, OPP_PROF_OAK
	ld [wCurOpponent], a
	call UnNerfOakParty
	ld [wTrainerNo], a
	ld hl, UnNerfOakDefeatText
	ld de, UnNerfOakDefeatText
	call SaveEndBattleTextPointers
.done
	jp TextScriptEnd

.AskText:
	text "How about a battle"
	line "with me, <PLAYER>?"
	done

UnNerfOakParty:
	ld a, [wPlayerStarter]
	ld b, 2
	cp STARTER1
	jr z, .done
	inc b
	cp STARTER2
	jr z, .done
	ld b, 1
.done
	ld a, b
	ret

UnNerfOakDefeatText:
	text_asm
	ld hl, .NativeText
	call PrintText
	ld hl, .WaitText
	ret

.NativeText:
	text_far _OaksLabText_44247
	text_end

.WaitText:
	text_promptbutton
	text_end

DEF UNNERF_OAK_TEXT_ID EQU $20

UnNerfOakLabScript:
	ld hl, wTrainerClass
	ld a, [wIsInBattle]
	inc a
	jr nz, .notLost
	ld [hl], a
	ret
.notLost
	ld a, [hl]
	cp PROF_OAK
	ret nz
	xor a
	ld [hl], a
	ld hl, wMapTextPtr
	ld a, [hli]
	ld h, [hl]
	ld l, a
	push hl
	ld hl, UnNerfOakLabTextPointers - 2 * (UNNERF_OAK_TEXT_ID - 1)
	call .setTextPtr
	ld a, UNNERF_OAK_TEXT_ID
	ldh [hSpriteIndexOrTextID], a
	call DisplayTextID
	pop hl
.setTextPtr
	ld a, l
	ld [wMapTextPtr], a
	ld a, h
	ld [wMapTextPtr + 1], a
	ret

UnNerfOakLabTextPointers:
	dw UnNerfOakLabText

UnNerfOakLabText:
	text_asm
	ld b, BANK(GaryText3)
	ld hl, GaryText3 + 1
	call Bankswitch
	jp TextScriptEnd
