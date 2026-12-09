; UNC REMATCH, tree part for pokeyellow-jp (Pocket Monsters Pikachu, Japanese text).
; Included from main.asm. Everything here exists only with UNC_REMATCH.
IF DEF(UNC_REMATCH)

INCLUDE "engine/unc_rematch_layout.inc" ; addresses and the LEVEL255 signature (per tree)
DEF UNC_RM_HOME_FARPRINT EQU 1 ; texts stay in the map banks (no far text command in this engine)
IF !DEF(TRAINER_BATTLE)
DEF TRAINER_BATTLE EQU 2
ENDC
INCLUDE "engine/unc_rematch_core.asm"

UncRematchAskText:
	text "ほんきの　チームで"
	line "もういちど　しょうぶ　する？"
	done

UncRematchWinText:
	text "おみごと！"
	line "ほんきの　チームに　かつとは！"
	prompt

; order = rematch/out/<game>.json leaders (brock .. champion)
UncRematchLeaders:
	unc_rm_leader OPP_BROCK, 1, 234, 0, 0, 0, PewterGymReceivedTM34Text, PewterGymTM34NoRoomText ; the gym's own texts (map bank)
	unc_rm_leader OPP_MISTY, 2, 211, 0, 0, 0, CeruleanGymMistyReceivedTM11Text, CeruleanGymMistyTM11NoRoomText ; the gym's own texts (map bank)
	unc_rm_leader OPP_LT_SURGE, 3, 224, 0, 0, 0, VermilionGymLTSurgeReceivedTM24Text, VermilionGymLTSurgeTM24NoRoomText ; the gym's own texts (map bank)
	unc_rm_leader OPP_ERIKA, 4, 221, 0, 0, 0, CeladonGymReceivedTM21Text, CeladonGymTM21NoRoomText ; the gym's own texts (map bank)
	unc_rm_leader OPP_KOGA, 5, 206, 0, 0, 0, FuchsiaGymKogaReceivedTM06Text, FuchsiaGymKogaTM06NoRoomText ; the gym's own texts (map bank)
	unc_rm_leader OPP_SABRINA, 6, 246, 0, 0, 0, SaffronGymSabrinaReceivedTM46Text, SaffronGymSabrinaTM46NoRoomText ; the gym's own texts (map bank)
	unc_rm_leader OPP_BLAINE, 7, 238, 0, 0, 0, CinnabarGymBlaineReceivedTM38Text, CinnabarGymBlaineTM38NoRoomText ; the gym's own texts (map bank)
	unc_rm_leader OPP_GIOVANNI, 8, 227, 0, 0, 0, ViridianGymGiovanniReceivedTM27Text, ViridianGymGiovanniTM27NoRoomText ; the gym's own texts (map bank)
	unc_rm_leader OPP_LORELEI,  0, 0, wEventFlags + EVENT_BEAT_LORELEIS_ROOM_TRAINER_0 / 8, 1 << (EVENT_BEAT_LORELEIS_ROOM_TRAINER_0 % 8), 0, 0, 0
	unc_rm_leader OPP_BRUNO,    0, 0, wEventFlags + EVENT_BEAT_BRUNOS_ROOM_TRAINER_0 / 8, 1 << (EVENT_BEAT_BRUNOS_ROOM_TRAINER_0 % 8), 0, 0, 0
	unc_rm_leader OPP_AGATHA,   0, 0, wEventFlags + EVENT_BEAT_AGATHAS_ROOM_TRAINER_0 / 8, 1 << (EVENT_BEAT_AGATHAS_ROOM_TRAINER_0 % 8), 0, 0, 0
	unc_rm_leader OPP_LANCE,    0, 0, wEventFlags + EVENT_BEAT_LANCES_ROOM_TRAINER_0 / 8, 1 << (EVENT_BEAT_LANCES_ROOM_TRAINER_0 % 8), 0, 0, 0
	unc_rm_leader OPP_RIVAL3,   0, 0, wChampionsRoomCurScript, $ff, UNC_RM_CHAMP_READY, 0, 0

IF !DEF(UNC_REMATCH_LIVE) ; POOL: the baked teams (LIVE drops them)
INCLUDE "data/unc_rematch_teams.inc"
ASSERT UNC_RM_TEAMS >= 1 && UNC_RM_TEAMS <= UNC_RM_JSON_TEAMS
ENDC

INCLUDE "engine/unc_gymteams.asm"
INCLUDE "engine/unc_rematch_stubs.asm"

ENDC
