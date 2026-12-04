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
	compare VAR_RESULT, 6
	goto_if_eq PgCh_PartyFull
	copyvar VAR_0x8004, VAR_RESULT
	givemon VAR_TEMP_1, 5, ITEM_NONE
	playfanfare MUS_OBTAIN_ITEM
	message PgCh_Text_Received
	waitfanfare
	waitmessage
	msgbox gText_NicknameReceivedPokemon, MSGBOX_YESNO
	compare VAR_RESULT, YES
	call_if_eq Common_EventScript_NameReceivedPartyMon
	setvar VAR_TEMP_2, 1
PgCh_Return:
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

	.align 2
	.include "pgtexts.inc"
