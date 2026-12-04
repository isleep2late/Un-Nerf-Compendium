SECTION "Un-Nerf Stub BillsHouse", ROMX, BANK[$62]

UnNerfBillsGrandpa:
	checkevent EVENT_BEAT_ELITE_FOUR
	iffalse BillsGrandpa
	checkevent EVENT_GOT_THUNDERSTONE_FROM_BILLS_GRANDPA
	iffalse BillsGrandpa
	checkevent EVENT_TEMPORARY_UNTIL_MAP_RELOAD_1
	iftrue BillsGrandpa
	clearevent EVENT_SHOWED_LICKITUNG_TO_BILLS_GRANDPA
	clearevent EVENT_SHOWED_ODDISH_TO_BILLS_GRANDPA
	clearevent EVENT_SHOWED_STARYU_TO_BILLS_GRANDPA
	clearevent EVENT_SHOWED_GROWLITHE_VULPIX_TO_BILLS_GRANDPA
	clearevent EVENT_SHOWED_PICHU_TO_BILLS_GRANDPA
	clearevent EVENT_GOT_EVERSTONE_FROM_BILLS_GRANDPA
	clearevent EVENT_GOT_LEAF_STONE_FROM_BILLS_GRANDPA
	clearevent EVENT_GOT_WATER_STONE_FROM_BILLS_GRANDPA
	clearevent EVENT_GOT_FIRE_STONE_FROM_BILLS_GRANDPA
	clearevent EVENT_GOT_THUNDERSTONE_FROM_BILLS_GRANDPA
	sjump BillsGrandpa



SECTION "Un-Nerf Stub IlexForest", ROMX, BANK[$1b]

UnNerfIlexAfterCelebi:
	checkevent EVENT_BEAT_ELITE_FOUR
	iffalse .check
	clearevent EVENT_GOT_GS_BALL_FROM_GOLDENROD_POKEMON_CENTER
.check
	special CheckCaughtCelebi
	iffalse IlexForestShrineScript.DidntCatchCelebi
	sjump IlexForestShrineScript.UnNerfCaughtCelebi



SECTION "Un-Nerf Stub LakeOfRage", ROMX, BANK[$1c]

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



SECTION "Un-Nerf Stub ManiasHouse", ROMX, BANK[$27]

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



SECTION "Un-Nerf Stub OlivineGym", ROMX, BANK[$27]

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



SECTION "Un-Nerf Stub Pokecenter2F", ROMX, BANK[$64]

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



SECTION "Un-Nerf Stub Route25", ROMX, BANK[$67]

UnNerfKevin:
	checkevent EVENT_BEAT_ELITE_FOUR
	iffalse TrainerCooltrainermKevin
	checkevent EVENT_BEAT_COOLTRAINERM_KEVIN
	iffalse TrainerCooltrainermKevin
	checkevent EVENT_TEMPORARY_UNTIL_MAP_RELOAD_8
	iftrue TrainerCooltrainermKevin
	faceplayer
	opentext
	writetext CooltrainermKevinNuggetText
	promptbutton
	verbosegiveitem NUGGET
	iffalse TrainerCooltrainermKevin.NoRoomForNugget
	setevent EVENT_TEMPORARY_UNTIL_MAP_RELOAD_8
	sjump TrainerCooltrainermKevin.AfterBattle



SECTION "Un-Nerf Stub Route31", ROMX, BANK[$69]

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



SECTION "Un-Nerf Stub Route35GoldenrodGate", ROMX, BANK[$1a]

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



SECTION "Un-Nerf Stub TeamRocketBaseB2F", ROMX, BANK[$1b]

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




SECTION "Un-Nerf Stub TinTower1F", ROMX, BANK[$61]

UnNerfTinTower1FRainbow:
	checkevent EVENT_BEAT_ELITE_FOUR
	iffalse .ho_oh
	checkevent EVENT_FOUGHT_SUICUNE
	iffalse .ho_oh
	appear TINTOWER1F_SUICUNE
.ho_oh
	checkevent EVENT_FOUGHT_HO_OH
	sjump TinTower1FNPCsCallback.UnNerfHoOhCheck

UnNerfTinTower1FFought:
	clearevent EVENT_TIN_TOWER_1F_WISE_TRIO_1
	setevent EVENT_TIN_TOWER_1F_WISE_TRIO_2
	checkevent EVENT_BEAT_ELITE_FOUR
	iffalse .done
	appear TINTOWER1F_SUICUNE
.done
	endcallback

UnNerfTinTowerSuicuneScript:
	checkevent EVENT_FOUGHT_SUICUNE
	iffalse .done
	checkevent EVENT_BEAT_ELITE_FOUR
	iffalse .done
	faceplayer
	cry SUICUNE
	pause 20
	loadwildmon SUICUNE, 40
	loadvar VAR_BATTLETYPE, BATTLETYPE_SUICUNE
	startbattle
	disappear TINTOWER1F_SUICUNE
	reloadmapafterbattle
.done
	end



SECTION "Un-Nerf Stub VioletGym", ROMX, BANK[$1a]

UnNerfVioletGymFalkner:
	checkevent EVENT_GOT_TM31_MUD_SLAP
	iftrue VioletGymFalknerScript.SpeechAfterTM
	checkevent EVENT_BEAT_ELITE_FOUR
	iftrue VioletGymFalknerScript.UnNerfGiveMudSlap
	sjump VioletGymFalknerScript.UnNerfStory



SECTION "Un-Nerf Stub VioletPokecenter1F", ROMX, BANK[$1a]

UnNerfVioletAide:
	checkevent EVENT_BEAT_ELITE_FOUR
	iffalse VioletPokecenter1F_ElmsAideScript
	checkevent EVENT_GOT_TOGEPI_EGG_FROM_ELMS_AIDE
	iffalse VioletPokecenter1F_ElmsAideScript
	faceplayer
	opentext
	writetext VioletPokecenterElmsAideAskEggText
	yesorno
	iffalse .refused
	readvar VAR_PARTYCOUNT
	ifequal PARTY_LENGTH, VioletPokecenter1F_ElmsAideScript.PartyFull
	giveegg TOGEPI, EGG_LEVEL
	getstring STRING_BUFFER_4, VioletPokecenter1F_ElmsAideScript.eggname
	scall VioletPokecenter1F_ElmsAideScript.AideGivesEgg
	sjump VioletPokecenter1F_ElmsAideScript.UnNerfAfterEgg

.refused
	closetext
	end

IF DEF(UNC_REMATCH)
	EXPORT UnNerfJasmine ; REMATCH table (E3)
ENDC
