	.syntax unified
	.cpu arm7tdmi
	.thumb

	.section .hook_cleartemp,"ax"
	.thumb_func
	.global PG_Hook_ClearTemp
PG_Hook_ClearTemp:
	ldr r3, 1f
	bx r3
	.balign 4
1:	.word PG_ClearTempFieldEventData

	.thumb_set PG_FlagGet_T, PG_ADDR_FlagGet

	.section .hook_eon,"ax"
	.thumb_func
	.global PG_Hook_Eon
PG_Hook_Eon:
	push {lr}
	movs r0, #0x86
	lsls r0, r0, #4
	adds r0, r0, #4
	bl PG_FlagGet_T
	pop {r1}
	bx r1

	.section .hook_mirage,"ax"
	.thumb_func
	.global PG_Hook_Mirage
PG_Hook_Mirage:
.if PG_MIRAGE_ALWAYS
	movs r0, #1
	bx lr
.else
	ldr r3, 1f
	bx r3
	.balign 4
1:	.word PG_IsMirageIslandPresentPostgame
.endif

	.section .hook_mgman,"a"
	.global PG_Hook_MGMan
PG_Hook_MGMan:
	.byte 0x05
	.4byte PG_MysteryGiftMan

	.section .hook_steven,"a"
	.global PG_Hook_Steven
PG_Hook_Steven:
	.byte 0x05
	.4byte PG_Steven
