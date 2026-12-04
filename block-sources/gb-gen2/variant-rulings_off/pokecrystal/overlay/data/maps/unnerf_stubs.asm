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

IF DEF(UNC_REMATCH)
	EXPORT UnNerfJasmine ; REMATCH table (E3)
ENDC
