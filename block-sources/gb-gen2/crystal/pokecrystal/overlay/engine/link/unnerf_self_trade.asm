SECTION "UnNerf Self Trade", ROMX

UnNerfSelfTrade::
	ld b, PARTYMENUACTION_GIVE_MON
	farcall SelectTradeOrDayCareMon
	jp c, .cancel
	ld a, [wCurPartySpecies]
	cp EGG
	jp z, .egg
	ld [wPlayerTrademonSpecies], a
	ld [wOTTrademonSpecies], a
	ld [wNamedObjectIndex], a
	call GetBasePokemonName
	ld hl, wStringBuffer1
	ld de, wPlayerTrademonSpeciesName
	ld bc, MON_NAME_LENGTH
	call CopyBytes
	ld hl, wStringBuffer1
	ld de, wOTTrademonSpeciesName
	ld bc, MON_NAME_LENGTH
	call CopyBytes
	ld hl, wPartyMonNicknames
	ld a, [wCurPartyMon]
	call SkipNames
	push hl
	ld de, wPlayerTrademonNickname
	ld bc, MON_NAME_LENGTH
	call CopyBytes
	pop hl
	ld de, wOTTrademonNickname
	ld bc, MON_NAME_LENGTH
	call CopyBytes
	ld hl, wPlayerName
	ld de, wPlayerTrademonSenderName
	ld bc, NAME_LENGTH
	call CopyBytes
	ld hl, wPlayerName
	ld de, wOTTrademonSenderName
	ld bc, NAME_LENGTH
	call CopyBytes
	ld hl, wPartyMonOTs
	ld a, [wCurPartyMon]
	call SkipNames
	push hl
	ld de, wPlayerTrademonOTName
	ld bc, NAME_LENGTH
	call CopyBytes
	pop hl
	ld de, wOTTrademonOTName
	ld bc, NAME_LENGTH
	call CopyBytes
	ld hl, wPartyMon1ID
	ld a, [wCurPartyMon]
	call GetPartyLocation
	ld a, [hli]
	ld [wPlayerTrademonID], a
	ld [wOTTrademonID], a
	ld a, [hl]
	ld [wPlayerTrademonID + 1], a
	ld [wOTTrademonID + 1], a
	ld hl, wPartyMon1DVs
	ld a, [wCurPartyMon]
	call GetPartyLocation
	ld a, [hli]
	ld [wPlayerTrademonDVs], a
	ld [wOTTrademonDVs], a
	ld a, [hl]
	ld [wPlayerTrademonDVs + 1], a
	ld [wOTTrademonDVs + 1], a
	ld hl, wPartyMon1Species
	ld a, [wCurPartyMon]
	call GetPartyLocation
	ld b, h
	ld c, l
	farcall GetCaughtGender
	ld a, c
	ld [wPlayerTrademonCaughtData], a
	ld [wOTTrademonCaughtData], a
	ld hl, UnNerfSelfTradeCableText
	call PrintText
	ld a, [wCurPartyMon]
	push af
	call DisableSpriteUpdates
	predef TradeAnimation
	pop af
	ld [wCurPartyMon], a
	ld a, LINK_TRADECENTER
	ld [wLinkMode], a
	ld a, TRUE
	ld [wForceEvolution], a
	callfar EvolvePokemon
	xor a
	ld [wLinkMode], a
	ld [wForceEvolution], a
	call ReturnToMapWithSpeechTextbox
	call RestartMapMusic
	ld hl, UnNerfSelfTradeDoneText
	jp PrintText

.egg
	ld hl, UnNerfSelfTradeEggText
	jp PrintText

.cancel
	ret

UnNerfSelfTradeCableText:
	text "Connecting to"
	line "yourself…"
	done

UnNerfSelfTradeDoneText:
	text "Your #MON came"
	line "back to you!"
	prompt

UnNerfSelfTradeEggText:
	text "An EGG can't be"
	line "traded."
	prompt
