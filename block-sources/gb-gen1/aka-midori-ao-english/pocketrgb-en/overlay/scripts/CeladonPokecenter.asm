CeladonPokecenter_Script:
	call Serial_TryEstablishingExternallyClockedConnection
	jp EnableAutoTextBoxDrawing

CeladonPokecenter_TextPointers:
	dw CeladonHealNurseText
	dw CeladonPokecenterText2
	dw CeladonPokecenterText3
	dw CeladonTradeNurseText
IF DEF(UNC_PCEVENTS)
	dw CeladonPokecenterUncDeliveryText
ENDC

CeladonTradeNurseText:
	script_cable_club_receptionist

CeladonHealNurseText:
	script_pokecenter_nurse

CeladonPokecenterText2:
	text_far _CeladonPokecenterText2
	text_end

CeladonPokecenterText3:
	text_far _CeladonPokecenterText3
	text_end

IF DEF(UNC_PCEVENTS)

CeladonPokecenterUncDeliveryText:
	text_asm
	farcall UncPCDelivery
	jp TextScriptEnd
ENDC
