LavenderPokecenter_Script:
	call Serial_TryEstablishingExternallyClockedConnection
	jp EnableAutoTextBoxDrawing

LavenderPokecenter_TextPointers:
	dw LavenderHealNurseText
	dw LavenderPokecenterText2
	dw LavenderPokecenterText3
	dw LavenderTradeNurseText
IF DEF(UNC_PCEVENTS)
	dw LavenderPokecenterUncDeliveryText
ENDC

LavenderTradeNurseText:
	script_cable_club_receptionist

LavenderHealNurseText:
	script_pokecenter_nurse

LavenderPokecenterText2:
	text_far _LavenderPokecenterText2
	text_end

LavenderPokecenterText3:
	text_far _LavenderPokecenterText3
	text_end

IF DEF(UNC_PCEVENTS)

LavenderPokecenterUncDeliveryText:
	text_asm
	farcall UncPCDelivery
	jp TextScriptEnd
ENDC
