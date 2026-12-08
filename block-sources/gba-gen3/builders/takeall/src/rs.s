#define TRUE 1
#define FALSE 0
#include "constants/global.h"
#include "constants/flags.h"
#include "constants/vars.h"
#include "constants/items.h"
#include "constants/species.h"
#include "constants/songs.h"
#include "constants/game_stat.h"
	.include "include/macros/event.inc"

	.section .text.cave, "ax", %progbits

	.global PgCh_Bag
PgCh_Bag:
	goto_if_set FLAG_RESCUED_BIRCH, PgCh_BagExtra
	setflag FLAG_SYS_POKEMON_GET
	setflag FLAG_RESCUED_BIRCH
	goto PG_BAG_RESUME

PgCh_BagExtra:
	compare VAR_STARTER_MON, 0
	goto_if_eq PgCh_Bag1
	goto_if_set PG_FLAG_STARTER_0, PgCh_Bag1
	setvar VAR_TEMP_1, SPECIES_TREECKO
	call PgCh_BagOffer
	compare VAR_TEMP_2, 0
	goto_if_eq PgCh_Bag1
	compare VAR_TEMP_2, 2
	goto_if_eq PgCh_BagEnd
	setflag PG_FLAG_STARTER_0
	goto PgCh_BagGiven

PgCh_Bag1:
	compare VAR_STARTER_MON, 1
	goto_if_eq PgCh_Bag2
	goto_if_set PG_FLAG_STARTER_1, PgCh_Bag2
	setvar VAR_TEMP_1, SPECIES_TORCHIC
	call PgCh_BagOffer
	compare VAR_TEMP_2, 0
	goto_if_eq PgCh_Bag2
	compare VAR_TEMP_2, 2
	goto_if_eq PgCh_BagEnd
	setflag PG_FLAG_STARTER_1
	goto PgCh_BagGiven

PgCh_Bag2:
	compare VAR_STARTER_MON, 2
	goto_if_eq PgCh_BagEnd
	goto_if_set PG_FLAG_STARTER_2, PgCh_BagEnd
	setvar VAR_TEMP_1, SPECIES_MUDKIP
	call PgCh_BagOffer
	compare VAR_TEMP_2, 1
	goto_if_ne PgCh_BagEnd
	setflag PG_FLAG_STARTER_2

PgCh_BagGiven:
	compare VAR_STARTER_MON, 0
	goto_if_eq PgCh_BagLeft1
	goto_if_unset PG_FLAG_STARTER_0, PgCh_BagEnd
PgCh_BagLeft1:
	compare VAR_STARTER_MON, 1
	goto_if_eq PgCh_BagLeft2
	goto_if_unset PG_FLAG_STARTER_1, PgCh_BagEnd
PgCh_BagLeft2:
	compare VAR_STARTER_MON, 2
	goto_if_eq PgCh_BagEmpty
	goto_if_unset PG_FLAG_STARTER_2, PgCh_BagEnd
PgCh_BagEmpty:
	removeobject VAR_LAST_TALKED
PgCh_BagEnd:
	release
	end

PgCh_BagOffer:
	setvar VAR_TEMP_2, 0
	showmonpic VAR_TEMP_1, 10, 3
	bufferspeciesname 0, VAR_TEMP_1
	bufferspeciesname 1, VAR_TEMP_1
	msgbox PgCh_Text_TakeStarter, MSGBOX_YESNO
	hidemonpic
	compare VAR_RESULT, NO
	goto_if_eq PgCh_Return
	getpartysize
	copyvar VAR_0x8004, VAR_RESULT
	givemon VAR_TEMP_1, 5, ITEM_NONE
	compare VAR_RESULT, 2
	goto_if_eq PgCh_PartyFull
	copyvar VAR_TEMP_3, VAR_RESULT
	playfanfare MUS_OBTAIN_ITEM
	message PgCh_Text_Received
	waitfanfare
	waitmessage
	compare VAR_TEMP_3, 1
	goto_if_eq PgCh_OfferPC
	msgbox gText_NicknameReceivedPokemon, MSGBOX_YESNO
	compare VAR_RESULT, YES
	call_if_eq Common_EventScript_NameReceivedPartyMon
	setvar VAR_TEMP_2, 1
PgCh_Return:
	return

PgCh_OfferPC:
	msgbox PgCh_Text_SentToPC, MSGBOX_DEFAULT
	setvar VAR_TEMP_2, 1
	return

PgCh_PartyFull:
	msgbox PgCh_Text_NoRoom, MSGBOX_DEFAULT
	setvar VAR_TEMP_2, 2
	return

	.global PgCh_FossilRootCheck
PgCh_FossilRootCheck:
	checkitemspace ITEM_ROOT_FOSSIL, 1
	compare VAR_RESULT, 0
	goto_if_eq Common_EventScript_ShowBagIsFull
	setorcopyvar VAR_0x8000, ITEM_ROOT_FOSSIL
	goto PG_ROOT_RESUME

	.global PgCh_FossilClawCheck
PgCh_FossilClawCheck:
	checkitemspace ITEM_CLAW_FOSSIL, 1
	compare VAR_RESULT, 0
	goto_if_eq Common_EventScript_ShowBagIsFull
	setorcopyvar VAR_0x8000, ITEM_CLAW_FOSSIL
	goto PG_CLAW_RESUME

	.global PgCh_SwitchAcroForMach
PgCh_SwitchAcroForMach:
	checkitem ITEM_MACH_BIKE, 1
	compare VAR_RESULT, 1
	goto_if_eq PG_KEEP_BIKE
	incrementgamestat GAME_STAT_TRADED_BIKES
	msgbox PG_TEXT_ACRO_FOR_MACH, MSGBOX_DEFAULT
	giveitem ITEM_MACH_BIKE
	goto PG_COME_BACK

	.global PgCh_SwitchMachForAcro
PgCh_SwitchMachForAcro:
	checkitem ITEM_ACRO_BIKE, 1
	compare VAR_RESULT, 1
	goto_if_eq PG_KEEP_BIKE
	incrementgamestat GAME_STAT_TRADED_BIKES
	msgbox PG_TEXT_MACH_FOR_ACRO, MSGBOX_DEFAULT
	giveitem ITEM_ACRO_BIKE
	goto PG_COME_BACK

	.global PgCh_Tooth
PgCh_Tooth:
	goto_if_set PG_FLAG_TOOTH, PG_CHOOSE_DIFFERENT
	goto PG_TOOTH_SCRIPT

	.global PgCh_Scale
PgCh_Scale:
	goto_if_set PG_FLAG_SCALE, PG_CHOOSE_DIFFERENT
	goto PG_SCALE_SCRIPT

	.global PgCh_ToothDone
PgCh_ToothDone:
	setflag PG_FLAG_TOOTH
	goto_if_unset PG_FLAG_SCALE, PG_TRADED_SCANNER
	goto PgCh_ScannerGone

	.global PgCh_ScaleDone
PgCh_ScaleDone:
	setflag PG_FLAG_SCALE
	goto_if_unset PG_FLAG_TOOTH, PG_TRADED_SCANNER
PgCh_ScannerGone:
	removeitem ITEM_SCANNER, 1
	msgbox PG_TEXT_HANDED_SCANNER, MSGBOX_DEFAULT
	setflag FLAG_EXCHANGED_SCANNER
	goto PG_TRADED_SCANNER


	.global PgSt_Start
PgSt_Start:
	special CloseLink
	msgbox PgSt_Text_Ask, MSGBOX_YESNO
	compare VAR_RESULT, NO
	goto_if_eq PG_ABORT_LINK
	special SelectMonForNPCTrade
	waitstate
	compare VAR_0x8004, 6
	goto_if_ge PG_ABORT_LINK
	copyvar VAR_0x8005, VAR_0x8004
	setvar VAR_0x8004, 0
	callnative PgSt_Copy + 1
	compare VAR_RESULT, 0
	goto_if_ne PgSt_Mail
	special DoInGameTradeScene
	waitstate
	release
	end

PgSt_Mail:
	msgbox PgSt_Text_Mail, MSGBOX_DEFAULT
	goto PG_ABORT_LINK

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
