; UNC REMATCH, tree part for pokered/pokeyellow (English text).
; Included from main.asm. Everything here exists only with UNC_REMATCH.
IF DEF(UNC_REMATCH)

INCLUDE "engine/unc_rematch_layout.inc" ; addresses and the LEVEL255 signature (per tree)
INCLUDE "engine/unc_rematch_core.asm"

UncRematchAskText:
	text "Want a rematch"
	line "against my best?"
	done

UncRematchWinText:
	text "Incredible! You"
	line "beat my best!"
	prompt

MACRO unc_rm_tm_texts ; \1 key, \2 received text, \3 no-room text
UncRematchGot_\1:
	text_far \2
	sound_get_item_1
	text_promptbutton
	text_end
UncRematchFull_\1:
	text_far \3
	text_end
ENDM
	unc_rm_tm_texts brock, _PewterGymReceivedTM34Text, _PewterGymTM34NoRoomText
	unc_rm_tm_texts misty, _CeruleanGymMistyReceivedTM11Text, _CeruleanGymMistyTM11NoRoomText
	unc_rm_tm_texts lt_surge, _VermilionGymLTSurgeReceivedTM24Text, _VermilionGymLTSurgeTM24NoRoomText
	unc_rm_tm_texts erika, _CeladonGymReceivedTM21Text, _CeladonGymTM21NoRoomText
	unc_rm_tm_texts koga, _FuchsiaGymKogaReceivedTM06Text, _FuchsiaGymKogaTM06NoRoomText
	unc_rm_tm_texts sabrina, _SaffronGymSabrinaReceivedTM46Text, _SaffronGymSabrinaTM46NoRoomText
	unc_rm_tm_texts blaine, _CinnabarGymBlaineReceivedTM38Text, _CinnabarGymBlaineTM38NoRoomText
	unc_rm_tm_texts giovanni, _ViridianGymGiovanniReceivedTM27Text, _ViridianGymGiovanniTM27NoRoomText

; order = rematch/out/<game>.json leaders (brock .. champion)
UncRematchLeaders:
	unc_rm_leader OPP_BROCK,    1, 234, 0, 0, 0, UncRematchGot_brock, UncRematchFull_brock
	unc_rm_leader OPP_MISTY,    2, 211, 0, 0, 0, UncRematchGot_misty, UncRematchFull_misty
	unc_rm_leader OPP_LT_SURGE, 3, 224, 0, 0, 0, UncRematchGot_lt_surge, UncRematchFull_lt_surge
	unc_rm_leader OPP_ERIKA,    4, 221, 0, 0, 0, UncRematchGot_erika, UncRematchFull_erika
	unc_rm_leader OPP_KOGA,     5, 206, 0, 0, 0, UncRematchGot_koga, UncRematchFull_koga
	unc_rm_leader OPP_SABRINA,  6, 246, 0, 0, 0, UncRematchGot_sabrina, UncRematchFull_sabrina
	unc_rm_leader OPP_BLAINE,   7, 238, 0, 0, 0, UncRematchGot_blaine, UncRematchFull_blaine
	unc_rm_leader OPP_GIOVANNI, 8, 227, 0, 0, 0, UncRematchGot_giovanni, UncRematchFull_giovanni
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
