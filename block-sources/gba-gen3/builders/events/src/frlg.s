#define TRUE 1
#define FALSE 0
#include "constants/global.h"
#include "constants/flags.h"
#include "constants/vars.h"
#include "constants/items.h"
	.include "asm/macros.inc"
	.include "asm/macros/event.inc"

	.section .text.cave, "ax", %progbits

	.global PgCh_EvShow
PgCh_EvShow:
	goto_if_unset FLAG_SYS_GAME_CLEAR, PgCh_EvShowOrig
	call PgCh_EvAny
	goto_if_eq VAR_RESULT, 0, PgCh_EvShowOrig
	clearflag FLAG_HIDE_MG_DELIVERYMEN
	return

PgCh_EvShowOrig:
	.incbin "show.bin"
	goto PGE_SHOW_RESUME

	.global PgCh_EvMan
PgCh_EvMan:
	.incbin "man.bin"
	goto_if_unset FLAG_SYS_GAME_CLEAR, PgCh_EvManOrig
	call PgCh_EvAny
	goto_if_eq VAR_RESULT, 0, PgCh_EvManOrig
	.incbin "cut.bin"
	lock
	faceplayer
	textcolor NPC_TEXT_COLOR_MALE
	msgbox PgCh_Text_EvIntro, MSGBOX_DEFAULT
	goto_if_set FLAG_ENABLE_SHIP_NAVEL_ROCK, PgCh_EvAurora
	giveitem ITEM_MYSTIC_TICKET
	goto_if_eq VAR_RESULT, FALSE, PgCh_EvEnd
	setflag FLAG_ENABLE_SHIP_NAVEL_ROCK
PgCh_EvAurora:
	goto_if_set FLAG_ENABLE_SHIP_BIRTH_ISLAND, PgCh_EvDone
	giveitem ITEM_AURORA_TICKET
	goto_if_eq VAR_RESULT, FALSE, PgCh_EvEnd
	setflag FLAG_ENABLE_SHIP_BIRTH_ISLAND
PgCh_EvDone:
	msgbox PgCh_Text_EvHarbor, MSGBOX_DEFAULT
PgCh_EvEnd:
	release
	end

PgCh_EvManOrig:
	goto PGE_MAN_RESUME

PgCh_EvAny:
	setvar VAR_RESULT, 1
	goto_if_unset FLAG_ENABLE_SHIP_NAVEL_ROCK, PgCh_EvAnyEnd
	goto_if_unset FLAG_ENABLE_SHIP_BIRTH_ISLAND, PgCh_EvAnyEnd
	setvar VAR_RESULT, 0
PgCh_EvAnyEnd:
	return

	.include "pgtexts.inc"
