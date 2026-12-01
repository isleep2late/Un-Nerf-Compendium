#include "config.h"
#include "constants/global.h"
#include "constants/flags.h"
#include "constants/vars.h"
#include "constants/items.h"
#include "constants/species.h"
#include "constants/songs.h"
#include "constants/pokemon.h"
#include "constants/event_objects.h"
#include "constants/event_object_movement.h"
#include "constants/field_specials.h"
#include "constants/map_scripts.h"
#include "constants/maps.h"
#include "constants/moves.h"
#include "constants/party_menu.h"
#include "constants/script_menu.h"
#include "constants/battle.h"
#include "constants/item.h"
	.include "asm/macros.inc"
	.include "asm/macros/event.inc"
	.include "constants/constants.inc"

	.set PG_LOCALID_GRANITE_CAVE_STEVEN, 1
	.set PG_FLAG_VISIT_PICHU, FLAG_TEMP_1D
	.set PG_FLAG_VISIT_CARD, FLAG_TEMP_1E
	.set PG_FLAG_VISIT_NEWPLACE, FLAG_TEMP_1F

	.section .pgscripts,"a"

	.global PG_MysteryGiftMan
PG_MysteryGiftMan:
	goto_if_unset FLAG_SYS_GAME_CLEAR, CableClub_EventScript_TryWonderCardScript

PG_MG_Eon:
	goto_if_set FLAG_ENABLE_SHIP_SOUTHERN_ISLAND, PG_MG_Aurora
	checkitem ITEM_EON_TICKET
	goto_if_eq VAR_RESULT, TRUE, PG_MG_Aurora
	lock
	faceplayer
	msgbox MysteryGift_Text_TheresATicketForYou, MSGBOX_DEFAULT
	giveitem ITEM_EON_TICKET
	goto_if_eq VAR_RESULT, FALSE, PG_MG_Release
	setflag FLAG_ENABLE_SHIP_SOUTHERN_ISLAND
	setvar VAR_DISTRIBUTE_EON_TICKET, 0
	msgbox MysteryGift_Text_TryUsingItAtLilycovePort, MSGBOX_DEFAULT
	release
	end

PG_MG_Aurora:
	goto_if_set FLAG_RECEIVED_AURORA_TICKET, PG_MG_OldSeaMap
	goto_if_set FLAG_BATTLED_DEOXYS, PG_MG_OldSeaMap
	checkitem ITEM_AURORA_TICKET
	goto_if_eq VAR_RESULT, TRUE, PG_MG_OldSeaMap
	goto MysteryGiftScript_AuroraTicket

PG_MG_OldSeaMap:
	goto_if_set FLAG_RECEIVED_OLD_SEA_MAP, PG_MG_Mystic
	goto_if_set FLAG_CAUGHT_MEW, PG_MG_Mystic
	checkitem ITEM_OLD_SEA_MAP
	goto_if_eq VAR_RESULT, TRUE, PG_MG_Mystic
	goto MysteryGiftScript_OldSeaMap

PG_MG_Mystic:
	goto_if_set FLAG_RECEIVED_MYSTIC_TICKET, PG_MG_Pichu
	goto_if_set FLAG_CAUGHT_LUGIA, PG_MG_Pichu
	goto_if_set FLAG_CAUGHT_HO_OH, PG_MG_Pichu
	checkitem ITEM_MYSTIC_TICKET
	goto_if_eq VAR_RESULT, TRUE, PG_MG_Pichu
	goto MysteryGiftScript_MysticTicket

PG_MG_Pichu:
	goto_if_set PG_FLAG_VISIT_PICHU, PG_MG_WonderCard
PG_MG_PichuVBase:
	setvaddress PG_MG_PichuVBase
	specialvar VAR_GIFT_PICHU_SLOT, CalculatePlayerPartyCount
	goto_if_eq VAR_GIFT_PICHU_SLOT, PARTY_SIZE, SurfPichu_FullParty
	setflag PG_FLAG_VISIT_PICHU
	call SurfPichu_GiveEgg
	lock
	faceplayer
	message sText_MysteryGiftEgg
	waitmessage
	waitbuttonpress
	playfanfare MUS_OBTAIN_ITEM
	waitfanfare
	release
	end

PG_MG_WonderCard:
	goto_if_set PG_FLAG_VISIT_CARD, PG_MG_NewPlacement
	setflag PG_FLAG_VISIT_CARD
	specialvar VAR_RESULT, ValidateSavedWonderCard
	goto_if_eq VAR_RESULT, TRUE, CableClub_EventScript_TryWonderCardScript

PG_MG_NewPlacement:
#if PG_NEW_PLACEMENT
	goto_if_set PG_FLAG_VISIT_NEWPLACE, PG_MG_AlteringCave
	setflag PG_FLAG_VISIT_NEWPLACE
	lock
	faceplayer
	msgbox PG_Text_EventMonForYou, MSGBOX_DEFAULT
	givemon SPECIES_JIRACHI, 5
	goto_if_eq VAR_RESULT, MON_CANT_GIVE, Common_EventScript_NoMoreRoomForPokemon
	bufferspeciesname STR_VAR_1, SPECIES_JIRACHI
	playfanfare MUS_OBTAIN_ITEM
	message PG_Text_ObtainedEventMon
	waitmessage
	waitfanfare
	waitbuttonpress
	givemon SPECIES_CELEBI, 10
	goto_if_eq VAR_RESULT, MON_CANT_GIVE, Common_EventScript_NoMoreRoomForPokemon
	bufferspeciesname STR_VAR_1, SPECIES_CELEBI
	playfanfare MUS_OBTAIN_ITEM
	message PG_Text_ObtainedEventMon
	waitmessage
	waitfanfare
	waitbuttonpress
	msgbox gText_ThankYouForAccessingMysteryGift, MSGBOX_DEFAULT
	release
	end
#endif

PG_MG_AlteringCave:
	goto MysteryGiftScript_AlteringCave

PG_MG_Release:
	release
	end

	.global PG_Steven
PG_Steven:
	lock
	faceplayer
	goto_if_unset FLAG_SYS_GAME_CLEAR, PG_Steven_Original
	goto_if_unset FLAG_DELIVERED_STEVEN_LETTER, PG_Steven_Original
	msgbox GraniteCave_StevensRoom_Text_ThankYouTakeThis, MSGBOX_DEFAULT
	giveitem ITEM_TM_STEEL_WING
	goto_if_eq VAR_RESULT, FALSE, PG_Steven_BagFull
	msgbox GraniteCave_StevensRoom_Text_IveGotToHurryAlong, MSGBOX_DEFAULT
	closemessage
	call_if_eq VAR_FACING, DIR_NORTH, GraniteCave_StevensRoom_EventScript_StevenExitNorth
	call_if_eq VAR_FACING, DIR_SOUTH, GraniteCave_StevensRoom_EventScript_StevenExitSouth
	call_if_eq VAR_FACING, DIR_WEST, GraniteCave_StevensRoom_EventScript_StevenExitWestEast
	call_if_eq VAR_FACING, DIR_EAST, GraniteCave_StevensRoom_EventScript_StevenExitWestEast
	playse SE_EXIT
	removeobject PG_LOCALID_GRANITE_CAVE_STEVEN
	release
	end

PG_Steven_BagFull:
	msgbox GraniteCave_StevensRoom_Text_OhBagIsFull, MSGBOX_DEFAULT
	release
	end

PG_Steven_Original:
	msgbox GraniteCave_StevensRoom_Text_ImStevenLetterForMe, MSGBOX_DEFAULT
	goto PG_Steven_Resume

#if PG_NEW_PLACEMENT
PG_Text_EventMonForYou:
	.string "Thank you for using the MYSTERY\n"
	.string "GIFT System.\p"
	.string "You must be {PLAYER}.\n"
	.string "There are POKéMON here for you.$"

PG_Text_ObtainedEventMon:
	.string "{PLAYER} received {STR_VAR_1}!$"
#endif
