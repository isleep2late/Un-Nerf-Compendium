VermilionPokecenter_Script:
	call Serial_TryEstablishingExternallyClockedConnection
	jp EnableAutoTextBoxDrawing

VermilionPokecenter_TextPointers:
	def_text_pointers
	dw_const VermilionPokecenterNurseText,            TEXT_VERMILIONPOKECENTER_NURSE
	dw_const VermilionPokecenterFishingGuruText,      TEXT_VERMILIONPOKECENTER_FISHING_GURU
	dw_const VermilionPokecenterSailorText,           TEXT_VERMILIONPOKECENTER_SAILOR
	dw_const VermilionPokecenterLinkReceptionistText, TEXT_VERMILIONPOKECENTER_LINK_RECEPTIONIST
	dw_const VermilionPokecenterChanseyText,          TEXT_VERMILIONPOKECENTER_CHANSEY
IF DEF(UNC_PCEVENTS)
	dw_const VermilionPokecenterUncDeliveryText, TEXT_VERMILIONPOKECENTER_UNC_DELIVERY
ENDC

VermilionPokecenterNurseText:
	script_pokecenter_nurse

VermilionPokecenterFishingGuruText:
	text "おなじ　レベルの　#でも"
	line "つよさは　まちまち　らしい"

	para "それに　ひとが　そだてた"
	line "#の　ほうが"
	cont "やせい　より　つよい　らしい"
	done

VermilionPokecenterSailorText:
	text "おれの　#"
	line "どく　くらったまま　あるいてたら"
	cont "ちから　つき　おったで！"
	done

VermilionPokecenterLinkReceptionistText:
	script_cable_club_receptionist

VermilionPokecenterChanseyText:
	text_asm
	callfar PokecenterChanseyText
	jp TextScriptEnd

IF DEF(UNC_PCEVENTS)

VermilionPokecenterUncDeliveryText:
	text_asm
	farcall UncPCDelivery
	jp TextScriptEnd
ENDC
