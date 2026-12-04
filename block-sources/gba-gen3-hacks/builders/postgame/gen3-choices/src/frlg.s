#define TRUE 1
#define FALSE 0
#include "constants/global.h"
#include "constants/flags.h"
#include "constants/vars.h"
#include "constants/items.h"
#include "constants/species.h"
#include "constants/songs.h"
#include "constants/event_objects.h"
	.include "asm/macros.inc"
	.include "asm/macros/event.inc"

	.section .text.cave, "ax", %progbits

	.global PgCh_ExtraStarter
PgCh_ExtraStarter:
	showmonpic VAR_TEMP_2, 10, 3
	textcolor NPC_TEXT_COLOR_MALE
	goto_if_eq VAR_TEMP_1, 0, PgCh_AskBulbasaur
	goto_if_eq VAR_TEMP_1, 1, PgCh_AskSquirtle
	msgbox PalletTown_ProfessorOaksLab_Text_OakChoosingCharmander, MSGBOX_YESNO
	goto PgCh_StarterAnswer

PgCh_AskBulbasaur:
	msgbox PalletTown_ProfessorOaksLab_Text_OakChoosingBulbasaur, MSGBOX_YESNO
	goto PgCh_StarterAnswer

PgCh_AskSquirtle:
	msgbox PalletTown_ProfessorOaksLab_Text_OakChoosingSquirtle, MSGBOX_YESNO
	goto PgCh_StarterAnswer

PgCh_StarterAnswer:
	call EventScript_RestorePrevTextColor
	goto_if_eq VAR_RESULT, NO, PalletTown_ProfessorOaksLab_EventScript_DeclinedStarter
	hidemonpic
	givemon VAR_TEMP_2, 5
	goto_if_eq VAR_RESULT, 2, EventScript_NoMoreRoomForPokemon
	copyvar VAR_TEMP_3, VAR_RESULT
	removeobject VAR_LAST_TALKED
	copyvar VAR_TEMP_1, VAR_TEMP_2
	bufferspeciesname STR_VAR_1, VAR_TEMP_2
	textcolor NPC_TEXT_COLOR_NEUTRAL
	message PalletTown_ProfessorOaksLab_Text_ReceivedMonFromOak
	waitmessage
	playfanfare MUS_OBTAIN_KEY_ITEM
	waitfanfare
	msgbox Text_GiveNicknameToThisMon, MSGBOX_YESNO
	goto_if_eq VAR_TEMP_3, 1, PgCh_StarterPC
	goto_if_eq VAR_RESULT, NO, PgCh_Release
	call EventScript_GetGiftMonPartySlot
	call EventScript_ChangePokemonNickname
	goto PgCh_Release

PgCh_StarterPC:
	goto_if_eq VAR_RESULT, NO, PgCh_StarterPCDone
	call EventScript_NameReceivedBoxMon
PgCh_StarterPCDone:
	call EventScript_TransferredToPC
PgCh_Release:
	release
	end

	.global PgCh_DomeFossil
PgCh_DomeFossil:
	goto_if_set FLAG_GOT_FOSSIL_FROM_MT_MOON, PgCh_DomeFossilSecond
	removeobject PG_LOCALID_DOME
	additem ITEM_DOME_FOSSIL, 1
	goto MtMoon_B2F_EventScript_DomeFossil + PG_FOSSIL_RESUME

PgCh_DomeFossilSecond:
	checkitemspace ITEM_DOME_FOSSIL, 1
	goto_if_eq VAR_RESULT, FALSE, EventScript_BagIsFull
	removeobject PG_LOCALID_DOME
	giveitem_msg MtMoon_B2F_Text_ObtainedDomeFossil, ITEM_DOME_FOSSIL, 1, MUS_OBTAIN_KEY_ITEM
	closemessage
	setflag FLAG_GOT_DOME_FOSSIL
	release
	end

	.global PgCh_HelixFossil
PgCh_HelixFossil:
	goto_if_set FLAG_GOT_FOSSIL_FROM_MT_MOON, PgCh_HelixFossilSecond
	removeobject PG_LOCALID_HELIX
	additem ITEM_HELIX_FOSSIL, 1
	goto MtMoon_B2F_EventScript_HelixFossil + PG_FOSSIL_RESUME

PgCh_HelixFossilSecond:
	checkitemspace ITEM_HELIX_FOSSIL, 1
	goto_if_eq VAR_RESULT, FALSE, EventScript_BagIsFull
	removeobject PG_LOCALID_HELIX
	giveitem_msg MtMoon_B2F_Text_ObtainedHelixFossil, ITEM_HELIX_FOSSIL, 1, MUS_OBTAIN_KEY_ITEM
	closemessage
	setflag FLAG_GOT_HELIX_FOSSIL
	release
	end

	.global PgCh_RevivedHelix
PgCh_RevivedHelix:
	goto_if_unset FLAG_GOT_DOME_FOSSIL, PgCh_RevivedTrue
	goto_if_unset FLAG_REVIVED_DOME, CinnabarIsland_PokemonLab_ExperimentRoom_EventScript_SetResultFalse
PgCh_RevivedTrue:
	setvar VAR_RESULT, TRUE
	return
