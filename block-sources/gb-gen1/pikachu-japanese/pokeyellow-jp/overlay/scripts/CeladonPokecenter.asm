CeladonPokecenter_Script:
	call Serial_TryEstablishingExternallyClockedConnection
	jp EnableAutoTextBoxDrawing

CeladonPokecenter_TextPointers:
	def_text_pointers
	dw_const CeladonPokecenterNurseText,            TEXT_CELADONPOKECENTER_NURSE
	dw_const CeladonPokecenterGentlemanText,        TEXT_CELADONPOKECENTER_GENTLEMAN
	dw_const CeladonPokecenterBeautyText,           TEXT_CELADONPOKECENTER_BEAUTY
	dw_const CeladonPokecenterLinkReceptionistText, TEXT_CELADONPOKECENTER_LINK_RECEPTIONIST
	dw_const CeladonPokecenterChanseyText,          TEXT_CELADONPOKECENTER_CHANSEY
IF DEF(UNC_PCEVENTS)
	dw_const CeladonPokecenterUncDeliveryText, TEXT_CELADONPOKECENTER_UNC_DELIVERY
ENDC

CeladonPokecenterLinkReceptionistText:
	script_cable_club_receptionist

CeladonPokecenterNurseText:
	script_pokecenter_nurse

CeladonPokecenterGentlemanText:
	text "#のふえで　ねてる　#が"
	line "とび　おきるのは"

	para "ひとには　きこえない"
	line "とくべつな　おとも　でてる　からだよ"
	done

CeladonPokecenterBeautyText:
	text "セキチク　シティから　きたんだけど"
	line "サイクリング　ロード"
	cont "のぼりざか　だから　つかれちゃった！"
	done

CeladonPokecenterChanseyText:
	text_asm
	callfar PokecenterChanseyText
	jp TextScriptEnd

IF DEF(UNC_PCEVENTS)

CeladonPokecenterUncDeliveryText:
	text_asm
	farcall UncPCDelivery
	jp TextScriptEnd
ENDC
