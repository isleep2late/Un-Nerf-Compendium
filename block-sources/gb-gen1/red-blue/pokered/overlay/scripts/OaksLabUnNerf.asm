DEF UNNERF_OAK_TEXT_ID EQU $40

UnNerfOaksLab_Script:
	CheckEvent EVENT_UNNERF_OAK_BATTLE
	jr z, .resume
	ResetEvent EVENT_UNNERF_OAK_BATTLE
	callfar AnyPartyAlive
	ld a, d
	and a
IF DEF(_DEBUG)
	jr z, .lost
ELSE
	ret z
ENDC
	call UnNerfOakAfterBattle
.resume
	ld a, [wEventFlags + EVENT_PALLET_AFTER_GETTING_POKEBALLS_2 / 8]
	jp OaksLab_ScriptResume
IF DEF(_DEBUG)
.lost
	ld a, LOST_BATTLE
	ld [wIsInBattle], a
	add sp, 6
	jp HandleBlackOut
ENDC

UnNerfOakAfterBattle:
	ld hl, wCurMapTextPtr
	ld a, [hli]
	ld h, [hl]
	ld l, a
	push hl
	ld hl, UnNerfOakTextPointer - 2 * (UNNERF_OAK_TEXT_ID - 1)
	call .setPointer
	xor a
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a
	ld a, UNNERF_OAK_TEXT_ID
	ldh [hTextID], a
	call DisplayTextID
	pop hl
.setPointer
	ld a, l
	ld [wCurMapTextPtr], a
	ld a, h
	ld [wCurMapTextPtr + 1], a
	ret

UnNerfOakTextPointer:
	dw UnNerfOakAfterBattleText

UnNerfOakAfterBattleText:
	text_asm
	ld b, BANK(ChampionsRoomOakCongratulatesPlayerText)
	ld hl, ChampionsRoomOakCongratulatesPlayerText + 1
	call Bankswitch
	jp TextScriptEnd

UnNerfOakDefeatedText:
	text_asm
	ld hl, .Text
	call PrintText
	ld hl, .WaitText
	ret

.Text:
	text_far _DexRatingText_Own140To149
	text_end

.WaitText:
	text_promptbutton
	text_end

UnNerfOakAfterRating:
	ld a, [wNumHoFTeams]
	and a
	jp z, TextScriptEnd
	ld hl, .AskText
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jp nz, TextScriptEnd
	ld hl, wStatusFlags3
	set BIT_TALKED_TO_TRAINER, [hl]
	set BIT_PRINT_END_BATTLE_TEXT, [hl]
	ld hl, UnNerfOakDefeatedText
	ld d, h
	ld e, l
	call SaveEndBattleTextPointers
	ld a, OPP_PROF_OAK
	ld [wCurOpponent], a
	ld a, [wRivalStarter]
	ld b, 2
	cp STARTER2
	jr z, .gotParty
	inc b
	cp STARTER3
	jr z, .gotParty
	ld b, 1
.gotParty
	ld a, b
	ld [wTrainerNo], a
	SetEvent EVENT_UNNERF_OAK_BATTLE
	jp TextScriptEnd

.AskText:
	text "Ho ho! <PLAYER>,"
	line "care to battle me?"
	done
