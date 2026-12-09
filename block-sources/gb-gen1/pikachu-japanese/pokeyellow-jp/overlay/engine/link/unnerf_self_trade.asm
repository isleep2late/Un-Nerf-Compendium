SECTION "UnNerf Self Trade", ROMX

UnNerfSelfTrade::
	call SaveScreenTilesToBuffer2
	ld hl, UnNerfSelfTradeAskText
	call PrintText
	xor a
	ld [wMenuJoypadPollCount], a
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	ret nz
	xor a
	ld [wPartyMenuTypeOrMessageID], a
	ld [wMenuItemToSwap], a
	dec a
	ld [wUpdateSpritesEnabled], a
	call DisplayPartyMenu
	push af
	call UnNerfSelfTradeRestoreScreen
	pop af
	ret c
	ld a, [wCurPartySpecies]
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
	ld hl, UnNerfSelfTradeConnectText
	call PrintText
	ld a, [wWhichPokemon]
	push af
	call LoadHpBarAndStatusTilePatterns
	predef InternalClockTradeAnim
	pop af
	ld [wWhichPokemon], a
	ld a, TRUE
	ld [wForceEvolution], a
	ld a, LINK_STATE_TRADING
	ld [wLinkState], a
	callfar TryEvolvingMon
	xor a
	ld [wLinkState], a
	ld [wForceEvolution], a
	call PlayDefaultMusic
	call ClearScreen
	call UnNerfSelfTradeRestoreScreen
	farcall RedrawMapView
	ld hl, UnNerfSelfTradeDoneText
	jp PrintText

UnNerfSelfTradeRestoreScreen:
	call GBPalWhiteOutWithDelay3
	call RestoreScreenTilesAndReloadTilePatterns
	call ReloadTilesetTilePatterns
	call LoadScreenTilesFromBuffer2
	call Delay3
	call LoadGBPal
	ld c, 10
	call DelayFrames
	farjp LoadWildData

UnNerfSelfTradeAskText:
	text "つうしんの　あいてが　いません"
	line "じぶんと　こうかん　しますか？"
	done

UnNerfSelfTradeDoneText:
	text "ポケモンが　もどってきた！"
	prompt

UnNerfSelfTradeConnectText:
	text "じゃあ"
	line "ケーブルを　つないで<⋯>と"
	prompt
