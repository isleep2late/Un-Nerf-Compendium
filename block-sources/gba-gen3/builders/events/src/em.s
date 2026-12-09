#include "constants/global.h"
#include "constants/flags.h"
#include "constants/vars.h"
#include "constants/items.h"
	.include "asm/macros.inc"
	.include "asm/macros/event.inc"
	.include "constants/constants.inc"

	.section .text.cave, "ax", %progbits

	.global PgCh_EvShow
PgCh_EvShow:
	goto_if_unset FLAG_SYS_GAME_CLEAR, PgCh_EvShowOrig
	call PgCh_EvAny
	goto_if_eq VAR_RESULT, 0, PgCh_EvShowOrig
	clearflag FLAG_HIDE_POKEMON_CENTER_2F_MYSTERY_GIFT_MAN
	return

PgCh_EvShowOrig:
	.incbin "show.bin"
	goto PGE_SHOW_RESUME

	.global PgCh_EvMan
PgCh_EvMan:
	goto_if_unset FLAG_SYS_GAME_CLEAR, PgCh_EvManOrig
	call PgCh_EvAny
	goto_if_eq VAR_RESULT, 0, PgCh_EvManOrig
	lock
	faceplayer
	msgbox PgCh_Text_EvIntro, MSGBOX_DEFAULT
	goto_if_set FLAG_ENABLE_SHIP_SOUTHERN_ISLAND, PgCh_EvAurora
	giveitem ITEM_EON_TICKET
	goto_if_eq VAR_RESULT, FALSE, PgCh_EvEnd
	setflag FLAG_ENABLE_SHIP_SOUTHERN_ISLAND
PgCh_EvAurora:
	goto_if_set FLAG_ENABLE_SHIP_BIRTH_ISLAND, PgCh_EvMystic
	giveitem ITEM_AURORA_TICKET
	goto_if_eq VAR_RESULT, FALSE, PgCh_EvEnd
	setflag FLAG_ENABLE_SHIP_BIRTH_ISLAND
PgCh_EvMystic:
	goto_if_set FLAG_ENABLE_SHIP_NAVEL_ROCK, PgCh_EvMap
	giveitem ITEM_MYSTIC_TICKET
	goto_if_eq VAR_RESULT, FALSE, PgCh_EvEnd
	setflag FLAG_ENABLE_SHIP_NAVEL_ROCK
PgCh_EvMap:
	goto_if_set FLAG_ENABLE_SHIP_FARAWAY_ISLAND, PgCh_EvDone
	giveitem ITEM_OLD_SEA_MAP
	goto_if_eq VAR_RESULT, FALSE, PgCh_EvEnd
	setflag FLAG_ENABLE_SHIP_FARAWAY_ISLAND
PgCh_EvDone:
	msgbox PgCh_Text_EvHarbor, MSGBOX_DEFAULT
PgCh_EvEnd:
	release
	end

PgCh_EvManOrig:
	.incbin "man.bin"
	goto PGE_MAN_RESUME

PgCh_EvAny:
	setvar VAR_RESULT, 1
	goto_if_unset FLAG_ENABLE_SHIP_SOUTHERN_ISLAND, PgCh_EvAnyEnd
	goto_if_unset FLAG_ENABLE_SHIP_BIRTH_ISLAND, PgCh_EvAnyEnd
	goto_if_unset FLAG_ENABLE_SHIP_NAVEL_ROCK, PgCh_EvAnyEnd
	goto_if_unset FLAG_ENABLE_SHIP_FARAWAY_ISLAND, PgCh_EvAnyEnd
	setvar VAR_RESULT, 0
PgCh_EvAnyEnd:
	return

	.global PgCh_MewJp
PgCh_MewJp:
	.incbin "mew.bin"
	callnative PgCh_MewJpNative + 1
	return

	.align 2
	.thumb
	.syntax unified
PgCh_MewJpNative:
	push {r4, lr}
	ldr r4, =gEnemyParty
	adds r0, r4, #0
	movs r1, #2
	ldr r2, =PgCh_MewJpName
	ldr r3, =SetMonData
	bl PgCh_Bx3
	adds r0, r4, #0
	movs r1, #3
	ldr r2, =PgCh_MewJpLang
	ldr r3, =SetMonData
	bl PgCh_Bx3
	pop {r4}
	pop {r0}
	bx r0

	.global PgCh_GiveOt
PgCh_GiveOt:
	push {r4, r5, lr}
	sub sp, #8
	adds r4, r0, #0
	ldr r0, =gSaveBlock2Ptr
	ldr r5, [r0]
	movs r2, #0
PgCh_GiveOtCopy:
	ldrb r1, [r5, r2]
	mov r0, sp
	strb r1, [r0, r2]
	adds r2, #1
	cmp r2, #8
	blt PgCh_GiveOtCopy
	adds r0, r4, #0
	movs r1, #3
	movs r2, #0
	ldr r3, =GetMonData3
	bl PgCh_Bx3
	cmp r0, #1
	bne PgCh_GiveOtSet
	mov r0, sp
	movs r2, #0
PgCh_GiveOtFind:
	ldrb r1, [r0, r2]
	cmp r1, #0xFF
	beq PgCh_GiveOtPad
	adds r2, #1
	cmp r2, #5
	blt PgCh_GiveOtFind
PgCh_GiveOtPad:
	movs r1, #0xFF
	cmp r2, #6
	bge PgCh_GiveOtZero
	strb r1, [r0, r2]
	adds r2, #1
	b PgCh_GiveOtPad
PgCh_GiveOtZero:
	movs r1, #0
	strb r1, [r0, #6]
	strb r1, [r0, #7]
PgCh_GiveOtSet:
	adds r0, r4, #0
	movs r1, #7
	mov r2, sp
	ldr r3, =SetMonData
	bl PgCh_Bx3
	adds r0, r4, #0
	movs r1, #49
	adds r2, r5, #0
	adds r2, #8
	ldr r3, =SetMonData
	bl PgCh_Bx3
	adds r0, r4, #0
	movs r1, #1
	adds r2, r5, #0
	adds r2, #10
	ldr r3, =SetMonData
	bl PgCh_Bx3
	add sp, #8
	pop {r4, r5}
	pop {r0}
	bx r0

PgCh_Bx3:
	bx r3
	.pool
	.syntax divided
	.arm
	.align 2

PgCh_MewJpName:
	.byte 0x70, 0x85, 0x53, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF
PgCh_MewJpLang:
	.byte 1
	.align 2

	.include "pgtexts.inc"
