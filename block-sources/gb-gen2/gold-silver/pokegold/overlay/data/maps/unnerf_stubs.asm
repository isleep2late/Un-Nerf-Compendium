SECTION "Un-Nerf Stub IlexForest", ROMX, BANK[$45]

IF DEF(UNC_GS_CELEBI)
UnNerfIlexShrine:
	checkevent EVENT_BEAT_ELITE_FOUR
	iffalse IlexForestShrineScript
	checkevent EVENT_UNC_GS_CELEBI
	iftrue IlexForestShrineScript
	opentext
	writetext Text_IlexForestShrine
	waitbutton
	readvar VAR_PARTYCOUNT
	ifequal PARTY_LENGTH, .full
	closetext
	special FadeOutMusic
	pause 20
	cry CELEBI
	pause 20
	opentext
	writetext UnNerfCelebiReceivedText
	playsound SFX_CAUGHT_MON
	waitsfx
	givepoke CELEBI, 5, NO_ITEM, UnNerfCelebiName, UnNerfCelebiOT
	callasm UnNerfPCNYCelebi
	setevent EVENT_UNC_GS_CELEBI
	closetext
	special RestartMapMusic
	end

.full
	writetext UnNerfCelebiFullText
	waitbutton
	closetext
	end

UnNerfCelebiName:
	db "CELEBI@@@@@"

UnNerfCelebiOT:
	db "PCNYa@@@@@@"

UnNerfCelebiReceivedText:
	text "CELEBI came out"
	line "of the shrine!"

	para "<PLAYER> received"
	line "CELEBI!"
	done

UnNerfCelebiFullText:
	text "Something stirs in"
	line "the shrine, but"
	cont "your party is"
	cont "full."
	done

UnNerfPCNYCelebi:
	ld a, [wPartyCount]
	dec a
	ld [wCurPartyMon], a
	ld a, MON_POKERUS + 1
	call GetPartyParamLocation
	ld a, 5
	ld [hli], a
	ld [hl], $7f
	ret
ELSE
UnNerfIlexShrine:
	checkevent EVENT_BEAT_ELITE_FOUR
	iffalse IlexForestShrineScript
	checkevent EVENT_TEMPORARY_UNTIL_MAP_RELOAD_8
	iftrue IlexForestShrineScript
	opentext
	writetext Text_IlexForestShrine
	waitbutton
	closetext
	setevent EVENT_TEMPORARY_UNTIL_MAP_RELOAD_8
	special FadeOutMusic
	pause 20
	cry CELEBI
	pause 20
	loadwildmon CELEBI, 30
	startbattle
	reloadmapafterbattle
	end
ENDC



SECTION "Un-Nerf Stub LakeOfRage", ROMX, BANK[$49]

UnNerfRedGyarados:
	checkevent EVENT_BEAT_ELITE_FOUR
	iffalse RedGyarados
	opentext
	writetext LakeOfRageGyaradosCryText
	pause 15
	cry GYARADOS
	closetext
	loadwildmon GYARADOS, 30
	loadvar VAR_BATTLETYPE, BATTLETYPE_FORCESHINY
	startbattle
	disappear LAKEOFRAGE_GYARADOS
	reloadmapafterbattle
	end



SECTION "Un-Nerf Stub ManiasHouse", ROMX, BANK[$5d]

UnNerfManiaScript:
	checkevent EVENT_BEAT_ELITE_FOUR
	iffalse ManiaScript
	checkevent EVENT_MANIA_TOOK_SHUCKIE_OR_LET_YOU_KEEP_HIM
	iffalse ManiaScript
	checkevent EVENT_TEMPORARY_UNTIL_MAP_RELOAD_8
	iftrue ManiaScript
	setevent EVENT_TEMPORARY_UNTIL_MAP_RELOAD_8
	clearevent EVENT_MANIA_TOOK_SHUCKIE_OR_LET_YOU_KEEP_HIM
	clearevent EVENT_GOT_SHUCKIE
	sjump ManiaScript



SECTION "Un-Nerf Stub OlivineGym", ROMX, BANK[$51]

UnNerfJasmine:
	checkevent EVENT_BEAT_ELITE_FOUR
	iffalse OlivineGymJasmineScript
	checkevent EVENT_GOT_TM23_IRON_TAIL
	iffalse OlivineGymJasmineScript
	checkevent EVENT_TEMPORARY_UNTIL_MAP_RELOAD_8
	iftrue OlivineGymJasmineScript
	faceplayer
	opentext
	giveitem TM_PSYCH_UP
	iffalse .bag_full
	writetext Text_ReceivedTM09
	playsound SFX_ITEM
	waitsfx
	itemnotify
	setevent EVENT_TEMPORARY_UNTIL_MAP_RELOAD_8
	writetext Jasmine_GoodLuck
	waitbutton
	closetext
	end

.bag_full
	pocketisfull
	waitbutton
	closetext
	end



SECTION "Un-Nerf Stub Pokecenter2F", ROMX, BANK[$5c]

UnNerfPokecenter2FScene:
	special CheckMysteryGift
	ifnotequal 0, Pokecenter2FCheckMysteryGiftScene
	checkevent EVENT_BEAT_ELITE_FOUR
	iffalse .done
	checkevent EVENT_TEMPORARY_UNTIL_MAP_RELOAD_2
	iftrue .done
	clearevent EVENT_MYSTERY_GIFT_DELIVERY_GUY
	sdefer Pokecenter2F_AppearMysteryGiftDeliveryGuy
.done
	end

UnNerfPokecenter2FOfficer:
	special CheckMysteryGift
	ifnotequal 0, Pokecenter2FOfficerScript
	checkevent EVENT_BEAT_ELITE_FOUR
	iffalse Pokecenter2FOfficerScript
	faceplayer
	opentext
	checkevent EVENT_MYSTERY_GIFT_DELIVERY_GUY
	iftrue Pokecenter2FOfficerScript.AlreadyGotGift
	writetext Text_MysteryGiftDeliveryGuy_Intro
	yesorno
	iffalse Pokecenter2FOfficerScript.RefusedGift
	writetext Text_MysteryGiftDeliveryGuy_HereYouGo
	promptbutton
	waitsfx
	callasm UnNerfMysteryGiftDraw
	ifequal 0, .decoration
	verbosegiveitem ITEM_FROM_MEM
	iffalse .no_room
	setevent EVENT_MYSTERY_GIFT_DELIVERY_GUY
	sjump Pokecenter2FOfficerScript.AlreadyGotGift

.decoration
	writetext UnNerfMysteryGiftDecorationText
	playsound SFX_ITEM
	waitsfx
	waitbutton
	setevent EVENT_MYSTERY_GIFT_DELIVERY_GUY
	sjump Pokecenter2FOfficerScript.AlreadyGotGift

.no_room
	closetext
	end

UnNerfMysteryGiftDecorationText:
	text_far _ReceivedItemText
	text_end



SECTION "Un-Nerf Stub Route31", ROMX, BANK[$4a]

UnNerfRoute31MailRecipient:
	checkevent EVENT_BEAT_ELITE_FOUR
	iffalse Route31MailRecipientScript
	checkevent EVENT_GOT_TM50_NIGHTMARE
	iffalse Route31MailRecipientScript
	checkevent EVENT_TEMPORARY_UNTIL_MAP_RELOAD_8
	iftrue Route31MailRecipientScript
	faceplayer
	opentext
	verbosegiveitem TM_NIGHTMARE
	iffalse Route31MailRecipientScript.NoRoomForItems
	setevent EVENT_TEMPORARY_UNTIL_MAP_RELOAD_8
	sjump Route31MailRecipientScript.DescribeNightmare



SECTION "Un-Nerf Stub Route35GoldenrodGate", ROMX, BANK[$56]

UnNerfRandyScript:
	checkevent EVENT_BEAT_ELITE_FOUR
	iffalse RandyScript
	checkevent EVENT_GOT_HP_UP_FROM_RANDY
	iffalse RandyScript
	checkevent EVENT_TEMPORARY_UNTIL_MAP_RELOAD_8
	iftrue RandyScript
	faceplayer
	opentext
	writetext Route35GoldenrodGateRandyAskTakeThisMonToMyFriendText
	yesorno
	iffalse RandyScript.refused
	writetext Route35GoldenrodGateRandyThanksText
	promptbutton
	waitsfx
	readvar VAR_PARTYCOUNT
	ifequal PARTY_LENGTH, RandyScript.partyfull
	writetext Route35GoldenrodGatePlayerReceivedAMonWithMailText
	playsound SFX_KEY_ITEM
	waitsfx
	givepoke SPEAROW, 10, NO_ITEM, GiftSpearowName, GiftSpearowOTName
	givepokemail GiftSpearowMail
	setevent EVENT_TEMPORARY_UNTIL_MAP_RELOAD_8
	sjump RandyScript.gothpup



SECTION "Un-Nerf Stub TeamRocketBaseB2F", ROMX, BANK[$45]

UnNerfRocketElectrode1:
	checkevent EVENT_CLEARED_ROCKET_HIDEOUT
	iffalse RocketElectrode1
	checkevent EVENT_BEAT_ELITE_FOUR
	iffalse RocketElectrode1
	cry ELECTRODE
	loadwildmon ELECTRODE, 23
	startbattle
	iftrue TeamRocketBaseB2FReloadMap
	disappear TEAMROCKETBASEB2F_ELECTRODE1
	disappear TEAMROCKETBASEB2F_ELECTRODE4
	reloadmapafterbattle
	end

UnNerfRocketElectrode2:
	checkevent EVENT_CLEARED_ROCKET_HIDEOUT
	iffalse RocketElectrode2
	checkevent EVENT_BEAT_ELITE_FOUR
	iffalse RocketElectrode2
	cry ELECTRODE
	loadwildmon ELECTRODE, 23
	startbattle
	iftrue TeamRocketBaseB2FReloadMap
	disappear TEAMROCKETBASEB2F_ELECTRODE2
	disappear TEAMROCKETBASEB2F_ELECTRODE5
	reloadmapafterbattle
	end

UnNerfRocketElectrode3:
	checkevent EVENT_CLEARED_ROCKET_HIDEOUT
	iffalse RocketElectrode3
	checkevent EVENT_BEAT_ELITE_FOUR
	iffalse RocketElectrode3
	cry ELECTRODE
	loadwildmon ELECTRODE, 23
	startbattle
	iftrue TeamRocketBaseB2FReloadMap
	disappear TEAMROCKETBASEB2F_ELECTRODE3
	disappear TEAMROCKETBASEB2F_ELECTRODE6
	reloadmapafterbattle
	end




SECTION "Un-Nerf Stub VioletGym", ROMX, BANK[$56]

UnNerfVioletGymFalkner:
	checkevent EVENT_GOT_TM31_MUD_SLAP
	iftrue VioletGymFalknerScript.SpeechAfterTM
	checkevent EVENT_BEAT_ELITE_FOUR
	iftrue VioletGymFalknerScript.UnNerfGiveMudSlap
	sjump VioletGymFalknerScript.UnNerfStory

IF DEF(UNC_REMATCH)
	EXPORT UnNerfJasmine ; REMATCH table (E3)
ENDC
