#include "constants/global.h"
#include "constants/flags.h"
#include "constants/vars.h"
#include "constants/items.h"
#include "constants/species.h"
#include "constants/songs.h"
#include "constants/pokemon.h"
#include "constants/game_stat.h"
#include "constants/event_objects.h"
	.include "asm/macros.inc"
	.include "asm/macros/event.inc"
	.include "constants/constants.inc"

	.section .text.cave, "ax", %progbits

	.global PgCh_Bag
PgCh_Bag:
	goto_if_set FLAG_RESCUED_BIRCH, PgCh_BagExtra
	setflag FLAG_SYS_POKEMON_GET
	setflag FLAG_RESCUED_BIRCH
	goto PG_BAG_RESUME

PgCh_BagExtra:
	goto_if_eq VAR_STARTER_MON, 0, PgCh_Bag1
	goto_if_set PG_FLAG_STARTER_0, PgCh_Bag1
	setvar VAR_TEMP_1, SPECIES_TREECKO
	call PgCh_BagOffer
	goto_if_eq VAR_TEMP_2, 0, PgCh_Bag1
	goto_if_eq VAR_TEMP_2, 2, PgCh_BagEnd
	setflag PG_FLAG_STARTER_0
	goto PgCh_BagGiven

PgCh_Bag1:
	goto_if_eq VAR_STARTER_MON, 1, PgCh_Bag2
	goto_if_set PG_FLAG_STARTER_1, PgCh_Bag2
	setvar VAR_TEMP_1, SPECIES_TORCHIC
	call PgCh_BagOffer
	goto_if_eq VAR_TEMP_2, 0, PgCh_Bag2
	goto_if_eq VAR_TEMP_2, 2, PgCh_BagEnd
	setflag PG_FLAG_STARTER_1
	goto PgCh_BagGiven

PgCh_Bag2:
	goto_if_eq VAR_STARTER_MON, 2, PgCh_BagEnd
	goto_if_set PG_FLAG_STARTER_2, PgCh_BagEnd
	setvar VAR_TEMP_1, SPECIES_MUDKIP
	call PgCh_BagOffer
	goto_if_ne VAR_TEMP_2, 1, PgCh_BagEnd
	setflag PG_FLAG_STARTER_2

PgCh_BagGiven:
	goto_if_eq VAR_STARTER_MON, 0, PgCh_BagLeft1
	goto_if_unset PG_FLAG_STARTER_0, PgCh_BagEnd
PgCh_BagLeft1:
	goto_if_eq VAR_STARTER_MON, 1, PgCh_BagLeft2
	goto_if_unset PG_FLAG_STARTER_1, PgCh_BagEnd
PgCh_BagLeft2:
	goto_if_eq VAR_STARTER_MON, 2, PgCh_BagEmpty
	goto_if_unset PG_FLAG_STARTER_2, PgCh_BagEnd
PgCh_BagEmpty:
	removeobject VAR_LAST_TALKED
PgCh_BagEnd:
	release
	end

PgCh_BagOffer:
	setvar VAR_TEMP_2, 0
	showmonpic VAR_TEMP_1, 10, 3
	bufferspeciesname STR_VAR_1, VAR_TEMP_1
	msgbox PgCh_Text_TakeStarter, MSGBOX_YESNO
	goto_if_eq VAR_RESULT, NO, PgCh_OfferNo
	givemon VAR_TEMP_1, 5
	goto_if_eq VAR_RESULT, MON_GIVEN_TO_PARTY, PgCh_OfferParty
	goto_if_eq VAR_RESULT, MON_GIVEN_TO_PC, PgCh_OfferPC
	hidemonpic
	msgbox gText_NoMoreRoomForPokemon, MSGBOX_DEFAULT
	setvar VAR_TEMP_2, 2
	return

PgCh_OfferNo:
	hidemonpic
	return

PgCh_OfferParty:
	playfanfare MUS_OBTAIN_ITEM
	message PgCh_Text_Received
	waitmessage
	waitfanfare
	hidemonpic
	msgbox gText_NicknameThisPokemon, MSGBOX_YESNO
	goto_if_eq VAR_RESULT, NO, PgCh_OfferDone
	call Common_EventScript_GetGiftMonPartySlot
	call Common_EventScript_NameReceivedPartyMon
	goto PgCh_OfferDone

PgCh_OfferPC:
	playfanfare MUS_OBTAIN_ITEM
	message PgCh_Text_Received
	waitmessage
	waitfanfare
	hidemonpic
	msgbox gText_NicknameThisPokemon, MSGBOX_YESNO
	goto_if_eq VAR_RESULT, NO, PgCh_OfferPCDone
	call Common_EventScript_NameReceivedBoxMon
PgCh_OfferPCDone:
	call Common_EventScript_TransferredToPC
PgCh_OfferDone:
	setvar VAR_TEMP_2, 1
	return

	.global PgCh_JohtoClear
PgCh_JohtoClear:
	clearflag FLAG_HIDE_LITTLEROOT_TOWN_BIRCHS_LAB_POKEBALL_CYNDAQUIL
	clearflag FLAG_HIDE_LITTLEROOT_TOWN_BIRCHS_LAB_POKEBALL_TOTODILE
	clearflag FLAG_HIDE_LITTLEROOT_TOWN_BIRCHS_LAB_POKEBALL_CHIKORITA
	goto LittlerootTown_ProfessorBirchsLab_EventScript_SetJohtoStarterLayout

	.global PgCh_JohtoAfter
PgCh_JohtoAfter:
	setobjectxyperm PG_LOCALID_CYNDAQUIL, 8, 4
	setobjectxyperm PG_LOCALID_TOTODILE, 9, 4
	setobjectxyperm PG_LOCALID_CHIKORITA, 10, 4
	goto LittlerootTown_ProfessorBirchsLab_EventScript_SetAfterJohtoStarterLayout

	.global PgCh_SwitchAcroForMach
PgCh_SwitchAcroForMach:
	checkitem ITEM_MACH_BIKE
	goto_if_eq VAR_RESULT, TRUE, MauvilleCity_BikeShop_EventScript_KeepBike
	incrementgamestat GAME_STAT_TRADED_BIKES
	msgbox PG_TEXT_ACRO_FOR_MACH, MSGBOX_DEFAULT
	giveitem ITEM_MACH_BIKE
	goto MauvilleCity_BikeShop_EventScript_ComeBackToSwitchBikes

	.global PgCh_SwitchMachForAcro
PgCh_SwitchMachForAcro:
	checkitem ITEM_ACRO_BIKE
	goto_if_eq VAR_RESULT, TRUE, MauvilleCity_BikeShop_EventScript_KeepBike
	incrementgamestat GAME_STAT_TRADED_BIKES
	msgbox PG_TEXT_MACH_FOR_ACRO, MSGBOX_DEFAULT
	giveitem ITEM_ACRO_BIKE
	goto MauvilleCity_BikeShop_EventScript_ComeBackToSwitchBikes

	.global PgCh_Tooth
PgCh_Tooth:
	goto_if_set PG_FLAG_TOOTH, SlateportCity_Harbor_EventScript_ChooseDifferentTrade
	goto SlateportCity_Harbor_EventScript_DeepSeaTooth

	.global PgCh_Scale
PgCh_Scale:
	goto_if_set PG_FLAG_SCALE, SlateportCity_Harbor_EventScript_ChooseDifferentTrade
	goto SlateportCity_Harbor_EventScript_DeepSeaScale

	.global PgCh_ToothDone
PgCh_ToothDone:
	setflag PG_FLAG_TOOTH
	goto_if_unset PG_FLAG_SCALE, SlateportCity_Harbor_EventScript_TradedScanner
	goto PgCh_ScannerGone

	.global PgCh_ScaleDone
PgCh_ScaleDone:
	setflag PG_FLAG_SCALE
	goto_if_unset PG_FLAG_TOOTH, SlateportCity_Harbor_EventScript_TradedScanner
PgCh_ScannerGone:
	removeitem ITEM_SCANNER
	msgbox PG_TEXT_HANDED_SCANNER, MSGBOX_DEFAULT
	setflag FLAG_EXCHANGED_SCANNER
	goto SlateportCity_Harbor_EventScript_TradedScanner


	.global PgSt_Start
PgSt_Start:
	.byte 0x25
	.2byte PGS_CloseLink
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
	release
	end

PgSt_Mail:
	msgbox PgSt_Text_Mail, MSGBOX_DEFAULT
	goto CableClub_EventScript_AbortLink

	.global PgCh_MirageRoot
PgCh_MirageRoot:
	giveitem ITEM_ROOT_FOSSIL
	goto_if_eq VAR_RESULT, FALSE, PgCh_MirageKeep
	closemessage
	setflag FLAG_HIDE_MIRAGE_TOWER_ROOT_FOSSIL
	removeobject PG_LOCALID_ROOT
	goto_if_set FLAG_CHOSE_CLAW_FOSSIL, PgCh_MirageBoth
	setflag FLAG_CHOSE_ROOT_FOSSIL
	goto_if_unset FLAG_HIDE_MIRAGE_TOWER_CLAW_FOSSIL, PgCh_MirageKeep
	goto PgCh_MirageBoth

	.global PgCh_MirageClaw
PgCh_MirageClaw:
	giveitem ITEM_CLAW_FOSSIL
	goto_if_eq VAR_RESULT, FALSE, PgCh_MirageKeep
	closemessage
	setflag FLAG_HIDE_MIRAGE_TOWER_CLAW_FOSSIL
	removeobject PG_LOCALID_CLAW
	goto_if_set FLAG_CHOSE_ROOT_FOSSIL, PgCh_MirageBoth
	setflag FLAG_CHOSE_CLAW_FOSSIL
	goto_if_unset FLAG_HIDE_MIRAGE_TOWER_ROOT_FOSSIL, PgCh_MirageKeep
PgCh_MirageBoth:
	delay 30
	goto MirageTower_4F_EventScript_CollapseMirageTower

PgCh_MirageKeep:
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
