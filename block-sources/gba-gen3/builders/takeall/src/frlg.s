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

	.global PgSt_Start
PgSt_Start:
	.byte 0x25
	.2byte PGS_CloseLink
	textcolor NPC_TEXT_COLOR_NEUTRAL
	msgbox PgSt_Text_Ask, MSGBOX_YESNO
	goto_if_eq VAR_RESULT, NO, CableClub_EventScript_AbortLink
	.byte 0x25
	.2byte PGS_ChoosePartyMon
	.byte 0x27
	goto_if_ge VAR_0x8004, PARTY_SIZE, CableClub_EventScript_AbortLink
	copyvar VAR_0x8005, VAR_0x8004
	setvar VAR_0x8004, 0
	callnative PgSt_Copy + 1
	goto_if_ne VAR_RESULT, 0, PgSt_Mail
	.byte 0x25
	.2byte PGS_DoInGameTradeScene
	.byte 0x27
	.byte 0x25
	.2byte PGS_HelpSystem_Enable
	msgbox CableClub_Text_PleaseVisitAgain
	release
	end

PgSt_Mail:
	msgbox PgSt_Text_Mail
	goto CableClub_EventScript_AbortLink

	.global PgCh_Eevee
PgCh_Eevee:
	addvar PG_VAR_EEVEE, 1
	goto_if_lt PG_VAR_EEVEE, 5, PgCh_EeveeMore
	removeobject PG_LOCALID_EEVEE
	setflag FLAG_GOT_EEVEE
PgCh_EeveeMore:
	release
	end

	.align 2
	.thumb
	.syntax unified
PgSt_Copy:
	ldr r0, =gSpecialVar_0x8005
	ldrh r0, [r0]
	movs r1, #100
	muls r0, r1, r0
	ldr r1, =gPlayerParty
	adds r1, r1, r0
	movs r3, #85
	ldrb r2, [r1, r3]
	cmp r2, #0xFF
	bne PgSt_CopyMail
	ldr r0, =gEnemyParty
	movs r2, #25
PgSt_CopyLoop:
	ldmia r1!, {r3}
	stmia r0!, {r3}
	subs r2, r2, #1
	bne PgSt_CopyLoop
	movs r0, #0
	b PgSt_CopyOut
PgSt_CopyMail:
	movs r0, #1
PgSt_CopyOut:
	ldr r3, =gSpecialVar_Result
	strh r0, [r3]
	bx lr
	.pool
	.syntax divided
	.arm
	.align 2

	.align 2
	.include "pgtexts.inc"
