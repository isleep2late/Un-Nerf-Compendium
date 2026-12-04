UnNerfIsStarterSpeciesAtHL::
	ld a, [hl]
UnNerfIsStarterSpecies::
	cp $ff
	jr nz, .check
	scf
	ret
.check
	sub STARTER_PIKACHU
	and $fe
	ret

UnNerfBattleMovesBody::
	ld de, wEnemyMonMoves
	ld a, [wEnemyMonDVs + 1]
	ld c, a
	unnerf_special_move

UnNerfDockBody::
	call EnableAutoTextBoxDrawing
	ld a, 2
	ld [wNumSigns], a
	ld hl, wSignCoords
	xor a
	ld [hli], a
	ld a, 20
	ld [hli], a
	xor a
	ld [hli], a
	ld [hl], 21
	ld hl, wSignTextIDs
	ld a, TEXT_VERMILIONDOCK_TRUCK
	ld [hli], a
	ld [hl], a
	ld hl, wCurrentMapScriptFlags
	bit BIT_CUR_MAP_LOADED_1, [hl]
	res BIT_CUR_MAP_LOADED_1, [hl]
	call nz, UnNerfDockRemoveShip
	CheckEvent EVENT_UNNERF_TRUCK_MEW_PENDING
	jr z, .done
	ld a, [wBattleResult]
	cp $ff
	jr z, .done
	push af
	ResetEvent EVENT_UNNERF_TRUCK_MEW_PENDING
	pop af
	cp $2
	jr nz, .done
	ld a, [wEnemyMonSpecies2]
	cp MEW
	jr nz, .done
	call UnNerfDockCountParity
	ld b, a
	CheckEvent EVENT_UNNERF_TRUCK_MEW_PARITY
	ld a, 0
	jr z, .gotOld
	inc a
.gotOld
	cp b
	jr z, .done
	SetEvent EVENT_UNNERF_CAUGHT_TRUCK_MEW
.done
	ld hl, VermilionDock_Script.resume
	ret

UnNerfDockCountParity:
	ld a, [wPartyCount]
	ld b, a
	ld a, [wBoxCount]
	add b
	and 1
	ret

UnNerfDockRemoveShip:
	ld a, [wNumHoFTeams]
	and a
	jr z, .native
	ld b, S_S_TICKET
	predef GetQuantityOfItemInBag
	ld a, b
	and a
	jr z, .native
	CheckEvent EVENT_SS_ANNE_LEFT
	ret nz
	SetEvent EVENT_SS_ANNE_LEFT
	SetEventReuseHL EVENT_WALKED_PAST_GUARD_AFTER_SS_ANNE_LEFT
	SetEventReuseHL EVENT_STARTED_WALKING_OUT_OF_DOCK
	SetEventReuseHL EVENT_WALKED_OUT_OF_DOCK
	ret
.native
	CheckEvent EVENT_SS_ANNE_LEFT
	ret z
	ld a, 1
	ld [wNumberOfWarps], a
	hlowcoord 5, 1, VERMILION_DOCK_WIDTH
	ld a, $1
	call .row
	hlowcoord 5, 2, VERMILION_DOCK_WIDTH
	ld a, $d
	call .row
	farjp RedrawMapView

.row
	ld [hli], a
	ld [hli], a
	ld [hli], a
	ld [hl], a
	ret

UnNerfTruckBody::
	ld a, [wCurMap]
	cp OAKS_LAB
	jr nz, .truck
	ld hl, UnNerfClefairyBall
	ld b, BANK(UnNerfClefairyBall)
	jp Bankswitch
.truck
	CheckEvent EVENT_UNNERF_CAUGHT_TRUCK_MEW
	ld hl, .JustATruckText
	jr nz, .print
	ld a, [wStatusFlags1]
	bit BIT_STRENGTH_ACTIVE, a
	ld hl, .CouldMoveText
	jr z, .print
	SetEvent EVENT_UNNERF_TRUCK_MEW_PENDING
	call UnNerfDockCountParity
	jr z, .even
	SetEvent EVENT_UNNERF_TRUCK_MEW_PARITY
	jr .parityDone
.even
	ResetEvent EVENT_UNNERF_TRUCK_MEW_PARITY
.parityDone
	ld a, $ff
	ld [wBattleResult], a
	ld a, MEW
	ld [wCurOpponent], a
	ld a, 5
	ld [wCurEnemyLevel], a
	ld hl, .MovedText
.print
	call PrintText
	ld hl, TextScriptEnd
	ret

.JustATruckText:
	text "ふるい　トラックが"
	line "あるだけだ"
	done

.CouldMoveText:
	text "ふるい　トラックだ"

	para "かいりきを　つかえば"
	line "うらを　しらべられそうだ"
	done

.MovedText:
	text "トラックの　うらから"
	line "なにかが　とびだしてきた！"
	done
UnNerfOakBody::
	ld a, [wNumHoFTeams]
	and a
	jr z, .end
	ld hl, .WantToBattleText
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .end
	ld hl, wStatusFlags3
	set BIT_TALKED_TO_TRAINER, [hl]
	set BIT_PRINT_END_BATTLE_TEXT, [hl]
	ld hl, .DefeatedText
	ld d, h
	ld e, l
	call SaveEndBattleTextPointers
	ld a, OPP_PROF_OAK
	ld [wCurOpponent], a
	ld a, [wRivalStarter]
	dec a
	cp 3
	jr c, .gotParty
	xor a
.gotParty
	inc a
	ld [wTrainerNo], a
.end
	ld hl, TextScriptEnd
	ret

.WantToBattleText:
	text "オーキド『どうじゃ　<PLAYER>"
	line "わしと　しょうぶ　してみるか？"
	done

.DefeatedText:
	text_asm
	ld b, BANK(DexRatingText_Own140To149)
	ld hl, DexRatingText_Own140To149
	call FarPrintText
	ld hl, .WaitText
	ret

.WaitText:
	text_promptbutton
	text_end

UnNerfOakAfterBattle::
	ld a, [wTrainerClass]
	cp PROF_OAK
	ret nz
	callfar AnyPartyAlive
	ld a, d
	and a
	ret nz
	ld [wTrainerClass], a
	ret

UnNerfMapScriptBody::
	ld a, [wCurMap]
	cp OAKS_LAB
	jp nz, UnNerfDockBody
	ld a, [wTrainerClass]
	cp PROF_OAK
	jr nz, .done
	xor a
	ld [wTrainerClass], a
	call EnableAutoTextBoxDrawing
	ld hl, UnNerfOakLabTextPointer - 2 * (UNNERF_OAK_LAB_TEXT_ID - 1)
	call SetMapTextPointer
	ld hl, wTextPredefFlag
	set BIT_TEXT_PREDEF, [hl]
	ld a, UNNERF_OAK_LAB_TEXT_ID
	ldh [hTextID], a
.show
	call DisplayTextID
.shown
	call RestoreMapTextPointer
.done
	ld hl, OaksLabNoopScript
	ret

UnNerfOakLabTextPointer:
	dw UnNerfOakLabText

UnNerfOakLabText:
	text_asm
	ld b, BANK(ChampionsRoomOakCongratulatesPlayerText)
	ld hl, ChampionsRoomOakCongratulatesPlayerText + 1
	call Bankswitch
	jp TextScriptEnd

INCLUDE "engine/unnerf_route1.asm"
INCLUDE "engine/unnerf_areas.asm"
INCLUDE "engine/unnerf_items.asm"
INCLUDE "engine/unnerf_glitch.asm"
UnNerfBank3FEnd:
