#define TRUE 1
#define FALSE 0
#include "constants/global.h"
#include "constants/flags.h"
#include "constants/vars.h"
#include "constants/items.h"
#include "constants/species.h"
#include "constants/event_objects.h"
	.include "include/macros/event.inc"
#ifdef SAPPHIRE
#define PG_SPECIES_LEGEND SPECIES_KYOGRE
#else
#define PG_SPECIES_LEGEND SPECIES_GROUDON
#endif

	.set SAVEBLOCK1_ROAMER_ACTIVE, 0x3144 + 0x13

@ Ruby/Sapphire Un-Nerf post-game cave (UNC 5.4). Linked at the cave address
@ with --just-symbols=<pokeruby|pokesapphire>.elf, so every vanilla label below
@ is the retail address of that version.

	.section .text.cave, "ax", %progbits
	.syntax unified
	.thumb

@ ClearTempFieldEventData tail-jumps here (bx r3) after its memsets and three
@ FlagClears, with its own {lr} still pushed: clear FLAG_SYS_CTRL_OBJ_DELETE as
@ the original did, then, after the Champion, every flag in gPostgameRegenFlags.
	.align 2
	.global PostgameHook_ClearTempFieldEventData
	.thumb_func
PostgameHook_ClearTempFieldEventData:
	push {r4}
	ldr r0, =FLAG_SYS_CTRL_OBJ_DELETE
	ldr r3, =FlagClear + 1
	bl Postgame_CallR3
	ldr r0, =FLAG_SYS_GAME_CLEAR
	ldr r3, =FlagGet + 1
	bl Postgame_CallR3
	cmp r0, #0
	beq 2f
	ldr r4, =gPostgameRegenFlags
1:
	ldrh r0, [r4]
	ldr r1, =0xFFFF
	cmp r0, r1
	beq 2f
	ldr r3, =FlagClear + 1
	bl Postgame_CallR3
	adds r4, #2
	b 1b
2:
	pop {r4}
	pop {r0}
	bx r0

@ callnative from the Hall of Fame script: if the roaming Lati was started (TV
@ show) and is no longer active (caught or knocked out), start it again.
	.align 2
	.global Postgame_RestoreRoamer
	.thumb_func
Postgame_RestoreRoamer:
	push {lr}
	ldr r0, =FLAG_LATIOS_OR_LATIAS_ROAMING
	ldr r3, =FlagGet + 1
	bl Postgame_CallR3
	cmp r0, #0
	beq 1f
	ldr r0, =gSaveBlock1 + SAVEBLOCK1_ROAMER_ACTIVE
	ldrb r0, [r0]
	cmp r0, #0
	bne 1f
	ldr r3, =InitRoamer + 1
	bl Postgame_CallR3
1:
	pop {r0}
	bx r0

	.thumb_func
Postgame_CallR3:
	bx r3

	.ltorg


@ Flags cleared on every map load once FLAG_SYS_GAME_CLEAR is set.
	.section .rodata.cave, "a", %progbits
	.align 1
	.global gPostgameRegenFlags
gPostgameRegenFlags:
@ single-copy TM item balls (TM13 and TM29 are Game Corner prizes, left as they are)
	.2byte FLAG_ITEM_ABANDONED_SHIP_HIDDEN_FLOOR_ROOM_1_TM_RAIN_DANCE
	.2byte FLAG_ITEM_FIERY_PATH_1
	.2byte FLAG_ITEM_METEOR_FALLS_1F_1R_1
	.2byte FLAG_ITEM_METEOR_FALLS_B1F_2R_1
	.2byte FLAG_ITEM_MT_PYRE_6F_1
	.2byte FLAG_ITEM_MT_PYRE_EXTERIOR_2
	.2byte FLAG_ITEM_ROUTE111_1
	.2byte FLAG_ITEM_ROUTE115_2
	.2byte FLAG_ITEM_SAFARI_ZONE_NORTHWEST_1
	.2byte FLAG_ITEM_SCORCHED_SLAB_1
	.2byte FLAG_ITEM_SEAFLOOR_CAVERN_ROOM_9_1
	.2byte FLAG_ITEM_SHOAL_CAVE_LOW_TIDE_ICE_ROOM_1
@ HM item balls
	.2byte FLAG_ITEM_CAVE_OF_ORIGIN_B3F_1
	.2byte FLAG_ITEM_VICTORY_ROAD_B2F_1
	.2byte FLAG_ITEM_MOSSDEEP_STEVENS_HOUSE_HM08
@ Master Ball (Magma Hideout in Ruby, Aqua Hideout in Sapphire)
	.2byte FLAG_ITEM_MAGMA_HIDEOUT_B1F_1
	.2byte FLAG_ITEM_AQUA_HIDEOUT_B1F_2
@ vitamins, PP Up, Rare Candy item balls
	.2byte FLAG_ITEM_GRANITE_CAVE_B2F_2
	.2byte FLAG_ITEM_METEOR_FALLS_1F_1R_4
	.2byte FLAG_ITEM_ROUTE104_1
	.2byte FLAG_ITEM_ROUTE105_1
	.2byte FLAG_ITEM_ROUTE106_1
	.2byte FLAG_ITEM_ROUTE109_1
	.2byte FLAG_ITEM_ROUTE110_1
	.2byte FLAG_ITEM_ROUTE111_3
	.2byte FLAG_ITEM_ROUTE114_1
	.2byte FLAG_ITEM_ROUTE114_2
	.2byte FLAG_ITEM_ROUTE115_3
	.2byte FLAG_ITEM_ROUTE116_4
	.2byte FLAG_ITEM_ROUTE119_2
	.2byte FLAG_ITEM_ROUTE119_5
	.2byte FLAG_ITEM_ROUTE121_1
	.2byte FLAG_ITEM_ROUTE123_1
	.2byte FLAG_ITEM_ROUTE123_2
	.2byte FLAG_ITEM_ROUTE127_1
	.2byte FLAG_ITEM_ROUTE127_2
	.2byte FLAG_ITEM_ROUTE132_1
	.2byte FLAG_ITEM_SAFARI_ZONE_NORTHEAST_1
	.2byte FLAG_ITEM_SHOAL_CAVE_LOW_TIDE_INNER_ROOM_1
	.2byte FLAG_ITEM_VICTORY_ROAD_1F_2
@ hidden vitamins, PP Up, Rare Candy (the hidden TM32 is a Game Corner prize, left as it is)
	.2byte FLAG_HIDDEN_ITEM_LILYCOVE_CITY_PP_UP
	.2byte FLAG_HIDDEN_ITEM_4F
	.2byte FLAG_HIDDEN_ITEM_50
	.2byte FLAG_HIDDEN_ITEM_5F
	.2byte FLAG_HIDDEN_ITEM_56
	.2byte FLAG_HIDDEN_ITEM_38
	.2byte FLAG_HIDDEN_ITEM_39
	.2byte FLAG_HIDDEN_ITEM_4
	.2byte FLAG_HIDDEN_ITEM_43
	.2byte FLAG_HIDDEN_ITEM_5
	.2byte FLAG_HIDDEN_ITEM_47
	.2byte FLAG_HIDDEN_ITEM_45
	.2byte FLAG_HIDDEN_ITEM_46
	.2byte FLAG_HIDDEN_ITEM_27
	.2byte FLAG_HIDDEN_ITEM_8
	.2byte FLAG_HIDDEN_ITEM_24
	.2byte FLAG_HIDDEN_ITEM_13
	.2byte FLAG_HIDDEN_ITEM_16
	.2byte FLAG_HIDDEN_ITEM_19
@ gym leaders give their TM again with their own lines
	.2byte FLAG_RECEIVED_TM_ROCK_TOMB
	.2byte FLAG_RECEIVED_TM_BULK_UP
	.2byte FLAG_RECEIVED_TM_SHOCK_WAVE
	.2byte FLAG_RECEIVED_TM_OVERHEAT
	.2byte FLAG_RECEIVED_TM42
	.2byte FLAG_RECEIVED_TM_AERIAL_ACE
	.2byte FLAG_RECEIVED_TM_CALM_MIND
	.2byte FLAG_RECEIVED_TM_WATER_PULSE
@ single-copy TM gifts from people
	.2byte FLAG_RECEIVED_TM44
	.2byte FLAG_RECEIVED_TM45
	.2byte FLAG_RECEIVED_TM19
	.2byte FLAG_RECEIVED_TM_SLUDGE_BOMB
	.2byte FLAG_RECEIVED_TM41
	.2byte FLAG_RECEIVED_TM10
	.2byte FLAG_RECEIVED_TM46
	.2byte FLAG_RECEIVED_TM28
	.2byte FLAG_RECEIVED_TM05
	.2byte FLAG_RECEIVED_TM49
	.2byte FLAG_RECEIVED_TM31
	.2byte FLAG_RECEIVED_TM09
@ HM gifts from people with a plain give script
	.2byte FLAG_RECEIVED_HM01
	.2byte FLAG_RECEIVED_HM05
	.2byte FLAG_RECEIVED_HM06
	.2byte FLAG_RECEIVED_HM_SURF
@ givers that leave the map come back (Steven TM47, the museum grunt TM46)
	.2byte FLAG_HIDE_STEVEN_GRANITE_CAVE
	.2byte FLAG_HIDE_SCARED_GRUNT_OCEANIC_MUSEUM
@ legendaries and static encounters come back on re-entry
	.2byte FLAG_ENCOUNTERED_LATIAS_OR_LATIOS
	.2byte FLAG_HIDE_LEGEND_MON_CAVE_OF_ORIGIN
	.2byte FLAG_HIDE_RAYQUAZA
	.2byte FLAG_HIDE_REGIROCK
	.2byte FLAG_HIDE_REGICE
	.2byte FLAG_HIDE_REGISTEEL
	.2byte FLAG_HIDE_ELECTRODE_1_HIDEOUT
	.2byte FLAG_HIDE_ELECTRODE_2_HIDEOUT
	.2byte FLAG_HIDE_VOLTORB_1_NEW_MAUVILLE
	.2byte FLAG_HIDE_VOLTORB_2_NEW_MAUVILLE
	.2byte FLAG_HIDE_VOLTORB_3_NEW_MAUVILLE
	.2byte FLAG_HIDE_KECLEON_ROUTE120_3
	.2byte FLAG_HIDE_KECLEON_ROUTE120_4
	.2byte FLAG_HIDE_KECLEON_ROUTE120_5
	.2byte FLAG_HIDE_KECLEON_ROUTE120_6
	.2byte FLAG_HIDE_KECLEON_ROUTE120_7
	.2byte FLAG_HIDE_KECLEON_ROUTE119_1
	.2byte FLAG_HIDE_KECLEON_ROUTE119_2
	.2byte 0xFFFF

@ Event scripts.
	.section .data.cave, "a", %progbits

@ Hall of Fame: the original SetGameClearFlags, then the roaming Lati comes back
@ if it was caught or knocked out, then the Eon Ticket (the game's own obtain-item
@ text; the game's own bag-full text if there is no room, retried next Hall of Fame).
	.global Postgame_HallOfFame_SetGameClearFlags
Postgame_HallOfFame_SetGameClearFlags:
	call EverGrandeCity_HallOfFame_EventScript_SetGameClearFlags
	callnative Postgame_RestoreRoamer
	checkitem ITEM_EON_TICKET, 1
	compare VAR_RESULT, 1
	goto_if_eq Postgame_HallOfFame_HasEonTicket
	checkpcitem ITEM_EON_TICKET, 1
	compare VAR_RESULT, 1
	goto_if_eq Postgame_HallOfFame_HasEonTicket
	giveitem ITEM_EON_TICKET
	closemessage
	compare VAR_0x8007, 1
	goto_if_eq Postgame_HallOfFame_HasEonTicket
	return

Postgame_HallOfFame_HasEonTicket:
	setflag FLAG_SYS_HAS_EON_TICKET
	return

@ Granite Cave: after the Champion, Steven (back in his room on every entry) gives
@ TM47 again with his own lines, then leaves as he does in the story.
	.global Postgame_GraniteCave_Steven
Postgame_GraniteCave_Steven:
	goto_if_unset FLAG_SYS_GAME_CLEAR, GraniteCave_StevensRoom_EventScript_15CBFA
	goto_if_unset FLAG_DELIVERED_STEVEN_LETTER, GraniteCave_StevensRoom_EventScript_15CBFA
	lock
	faceplayer
	msgbox GraniteCave_StevensRoom_Text_194BDD, MSGBOX_DEFAULT
	giveitem ITEM_TM47_STEEL_WING
	compare VAR_0x8007, 0
	call_if_eq GraniteCave_StevensRoom_EventScript_15CC83
	goto GraniteCave_StevensRoom_EventScript_15CBFA + STEVEN_TAIL_OFFSET

@ Cave of Origin B4F, the 9,13 trigger (its var becomes VAR_TEMP_9): before the
@ story battle it runs the story script unchanged; after the Champion, Groudon
@ (Ruby) or Kyogre (Sapphire) comes down and battles again on every entry.
	.global Postgame_CaveOfOrigin_B4F_Trigger
Postgame_CaveOfOrigin_B4F_Trigger:
	compare VAR_CAVE_OF_ORIGIN_B4F_STATE, 0
	goto_if_eq CaveOfOrigin_B4F_EventScript_15DDD7
	setvar VAR_TEMP_9, 1
	goto_if_unset FLAG_SYS_GAME_CLEAR, Postgame_End
	goto_if_set FLAG_HIDE_LEGEND_MON_CAVE_OF_ORIGIN, Postgame_End
	lockall
	applymovement LOCALID_PLAYER, Common_Movement_WalkInPlaceFastestUp
	waitmovement 0
	applymovement 1, CaveOfOrigin_B4F_Movement_15DE7D
	waitmovement 0
	delay 60
	setwildbattle PG_SPECIES_LEGEND, 45, ITEM_NONE
	waitse
	playmoncry PG_SPECIES_LEGEND, 2
	delay 40
	waitmoncry
	setflag FLAG_SYS_CTRL_OBJ_DELETE
	special ScrSpecial_StartGroudonKyogreBattle
	waitstate
	clearflag FLAG_SYS_CTRL_OBJ_DELETE
	releaseall
	end

Postgame_End:
	end
