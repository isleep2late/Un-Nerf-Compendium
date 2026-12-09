SECTION "UnNerf Self Trade", ROMX[$4000], BANK[UNC_ST_BANK]

UncSelfTrade::
	call SaveScreenTilesToBuffer2
	ld hl, UncSTAskText
	call PrintText
	xor a
	ld [wMenuJoypadPollCount], a
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	ld hl, UncSTReservedText
	jp nz, PrintText
	xor a
	ld [wPartyMenuTypeOrMessageID], a
	ld [wMenuItemToSwap], a
	dec a
	ld [wUpdateSpritesEnabled], a
	call DisplayPartyMenu
	push af
	call UncSTRestoreScreen
	pop af
	ld hl, UncSTComeAgainText
	jp c, PrintText
	ld a, [wcf91]
	ld [wTradedPlayerMonSpecies], a
	ld [wTradedEnemyMonSpecies], a
	ld hl, wPartyMonOT
	ld bc, NAME_LENGTH
	ld a, [wWhichPokemon]
	call AddNTimes
	push hl
	ld de, wTradedPlayerMonOT
	ld bc, NAME_LENGTH
	call CopyData
	pop hl
	ld de, wTradedEnemyMonOT
	ld bc, NAME_LENGTH
	call CopyData
	ld hl, wPlayerName
	ld de, wLinkEnemyTrainerName
	ld bc, NAME_LENGTH
	call CopyData
	ld hl, wPartyMon1OTID
	ld bc, PARTYMON_STRUCT_LENGTH
	ld a, [wWhichPokemon]
	call AddNTimes
	push hl
	ld de, wTradedPlayerMonOTID
	ld bc, 2
	call CopyData
	pop hl
	ld de, wTradedEnemyMonOTID
	ld bc, 2
	call CopyData
	ld hl, UncSTConnectText
	call PrintText
	ld a, [wWhichPokemon]
	push af
	call LoadHpBarAndStatusTilePatterns
	ld a, PREDEF_TRADEANIM
	call Predef
	pop af
	ld [wWhichPokemon], a
	ld a, 1
	ld [wForceEvolution], a
	ld a, LINK_STATE_TRADING
	ld [wLinkState], a
	ld b, BANK_TryEvolvingMon
	ld hl, TryEvolvingMon
	call Bankswitch
	xor a
	ld [wLinkState], a
	ld [wForceEvolution], a
	call PlayDefaultMusic
	call ClearScreen
	call UncSTRestoreScreen
	ld b, BANK_RedrawMapView
	ld hl, RedrawMapView
	call Bankswitch
	ld hl, UncSTDoneText
	jp PrintText

UncSTRestoreScreen:
	call GBPalWhiteOutWithDelay3
	call RestoreScreenTilesAndReloadTilePatterns
	call ReloadTilesetTilePatterns
	call LoadScreenTilesFromBuffer2
	call Delay3
	call LoadGBPal
	ld c, 10
	call DelayFrames
	ld b, BANK_LoadWildData
	ld hl, LoadWildData
	jp Bankswitch

UncSTAskText:
	text "だれも　つないで　いません"
	line "ひとりで　こうかん　しますか？"
	done

UncSTConnectText:
	text "では　ケーブルを　つなぎます！"
	prompt

UncSTDoneText:
	text "ポケモンが"
	line "もどって　きた！"
	done
