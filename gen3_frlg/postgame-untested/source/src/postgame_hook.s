	.syntax unified
	.thumb
	.text
	.align 2
	.global PostgameHook
	.thumb_func
PostgameHook:
	push {r4, lr}
	ldr r3, =FlagClear
	bl CallR3
	ldr r0, =FLAG_SYS_GAME_CLEAR
	ldr r3, =FlagGet
	bl CallR3
	cmp r0, #0
	beq Done
	ldr r4, =PgItems
	bl ClearList
	ldr r4, =PgLegends
	bl ClearList
	ldr r4, =PgStatics
	bl ClearList
	ldr r0, =PgRoamer
	ldrh r0, [r0]
	cmp r0, #1
	bne Done
	ldr r0, =gSaveBlock1Ptr
	ldr r0, [r0]
	ldrb r1, [r0, #4]
	cmp r1, #ROAMER_MAP_GROUP
	bne Done
	ldr r2, =ROAMER_OFFSET
	adds r0, r0, r2
	ldrh r1, [r0, #8]
	cmp r1, #0
	beq Done
	ldrb r1, [r0, #0x13]
	cmp r1, #0
	bne Done
	ldr r3, =InitRoamer
	bl CallR3
Done:
	pop {r4}
	pop {r0}
	bx r0

	.thumb_func
ClearList:
	push {lr}
ClearListLoop:
	ldrh r0, [r4]
	ldr r1, =0xFFFF
	cmp r0, r1
	beq ClearListEnd
	ldr r3, =FlagClear
	bl CallR3
	adds r4, r4, #2
	b ClearListLoop
ClearListEnd:
	pop {r0}
	bx r0

	.thumb_func
CallR3:
	bx r3

	.pool
